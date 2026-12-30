// Native interpreter for straight-line, integer-array Clot programs.
// Other programs are handled by the full interpreter in the same checkout.
#include <algorithm>
#include <charconv>
#include <cstdint>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <limits>
#include <memory>
#include <numeric>
#include <string>
#include <string_view>
#include <unordered_map>
#include <unordered_set>
#include <variant>
#include <vector>
#include <unistd.h>

namespace {
namespace fs = std::filesystem;
using Int = std::int64_t;
using Array = std::vector<Int>;
using ArrayRef = std::shared_ptr<Array>;
using Value = std::variant<Int, ArrayRef, std::string>;
using Text = std::string_view;

struct Fallback {};

void require(bool ok) {
    if (!ok) throw Fallback{};
}

// Bound speculative work. Larger programs still run in the full interpreter.
constexpr std::size_t max_elements = 16 * 1024 * 1024;
constexpr std::size_t max_bytes = 128 * 1024 * 1024;

void append_int(std::string& out, Int value) {
    char buf[24];
    auto result = std::to_chars(buf, buf + sizeof buf, value);
    out.append(buf, result.ptr);
}

std::string format(const Array& values, bool lines) {
    std::string out;
    out.reserve(std::min(max_bytes, values.size() * 7 + 2));
    if (!lines) out += '[';
    for (auto v : values) {
        if (lines ? !out.empty() : out.size() > 1) out += lines ? "\n" : ", ";
        append_int(out, v);
        require(out.size() <= max_bytes);
    }
    if (!lines) out += ']';
    return out;
}

void emit(std::string& output, Value value) {
    if (auto n = std::get_if<Int>(&value)) {
        append_int(output, *n);
    } else {
        if (auto a = std::get_if<ArrayRef>(&value)) value = format(**a, false);
        auto& text = std::get<std::string>(value);
        require(output.size() + text.size() < max_bytes);
        if (output.empty()) output = std::move(text);
        else output += text;
    }
    output += '\n';
    require(output.size() <= max_bytes);
}

Int sum(const Array& values) {
    Int result = 0;
    for (Int v : values) {
        // Clot allows arbitrary-precision integers. Defer on signed overflow.
        if (v > 0) require(result <= std::numeric_limits<Int>::max() - v);
        if (v < 0) require(result >= std::numeric_limits<Int>::min() - v);
        result += v;
    }
    return result;
}

Value builtin(Text name, std::vector<Value> args) {
    require(args.size() == ((name == "repeat" || name == "find") ? 2u : 1u));
    if (name == "range" || name == "repeat") {
        Int n = std::get<Int>(args.back());
        require(n >= 0 && n <= Int(max_elements));
        if (name == "repeat") return std::make_shared<Array>(n, std::get<Int>(args[0]));
        auto values = std::make_shared<Array>(n);
        std::iota(values->begin(), values->end(), Int{0});
        return values;
    }

    auto& array = std::get<ArrayRef>(args[0]);
    const auto& xs = *array;
    if (name == "len") return Int(xs.size());
    if (name == "sum") return sum(xs);
    if (name == "lines") return format(xs, true);
    if (name == "find") {
        auto it = std::find(xs.begin(), xs.end(), std::get<Int>(args[1]));
        return it == xs.end() ? Int{-1} : Int(it - xs.begin());
    }
    if (name == "unique") {
        auto result = std::make_shared<Array>();
        std::unordered_set<Int> seen;
        for (auto v : xs) {
            if (!result->empty() && result->back() == v) continue;
            if (seen.insert(v).second) result->push_back(v);
        }
        return result;
    }

    require(name == "sort" || name == "reversed");
    if (name == "sort" && std::is_sorted(xs.begin(), xs.end())) return std::move(array);
    // A temporary can be reused. A named array must retain its original order.
    if (array.use_count() > 1) array = std::make_shared<Array>(xs);
    auto& dest = *array;
    if (name == "reversed") {
        std::reverse(dest.begin(), dest.end());
    } else {
        if (std::is_sorted(dest.rbegin(), dest.rend())) std::reverse(dest.begin(), dest.end());
        else std::sort(dest.begin(), dest.end());
    }
    return std::move(array);
}

class Interpreter {
    Text input;
    std::unordered_map<Text, Value> variables;

    char next() {
        while (!input.empty() && (input.front() == ' ' || input.front() == '\t'))
            input.remove_prefix(1);
        if (!input.empty() && input.front() == '#') {
            input.remove_prefix(std::min(input.size(), input.find('\n')));
        }
        return input.empty() ? '\0' : input.front();
    }

    bool take(char c) {
        if (next() != c) return false;
        input.remove_prefix(1);
        return true;
    }

    static bool letter(char c) {
        return c == '_' || (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z');
    }

    static bool digit(char c) { return c >= '0' && c <= '9'; }

    Text identifier() {
        require(letter(next()));
        std::size_t size = 1;
        while (size < input.size() && (letter(input[size]) || digit(input[size]))) ++size;
        auto name = input.substr(0, size);
        input.remove_prefix(size);
        return name;
    }

    // Array elements and function arguments follow the same comma grammar.
    template<class Receive>
    void sequence(char end, unsigned depth, Receive receive) {
        while (true) {
            while (take('\n')) {}
            if (take(end)) return;
            receive(expression(depth + 1));
            while (take('\n')) {}
            if (take(end)) return;
            require(take(','));
        }
    }

    Value primary(unsigned depth) {
        if (take('-')) {
            auto n = std::get<Int>(expression(depth + 1));
            require(n != std::numeric_limits<Int>::min());
            return -n;
        }
        if (take('(')) {
            auto value = expression(depth + 1);
            require(take(')'));
            return value;
        }
        if (take('[')) {
            auto values = std::make_shared<Array>();
            sequence(']', depth, [&](Value element) {
                require(values->size() < max_elements);
                values->push_back(std::get<Int>(element));
            });
            return values;
        }
        if (digit(next())) {
            Int number;
            auto parsed = std::from_chars(input.data(), input.data() + input.size(), number);
            auto count = parsed.ptr - input.data();
            require(parsed.ec == std::errc{} && count <= 19);
            input.remove_prefix(count);
            return number;
        }
        if (take('"')) {
            auto end = input.find('"');
            require(end != Text::npos);
            auto text = input.substr(0, end);
            for (char c : text) require(c >= ' ' && c != '\\');
            input.remove_prefix(end + 1);
            return std::string(text);
        }
        Text name = identifier();
        if (!take('(')) {
            auto it = variables.find(name);
            require(it != variables.end());
            return it->second;
        }
        std::vector<Value> args;
        sequence(')', depth, [&](Value arg) {
            require(args.size() < 2);
            args.push_back(std::move(arg));
        });
        return builtin(name, std::move(args));
    }

    Value expression(unsigned depth = 0) {
        require(depth < 100);
        Value value = primary(depth);
        while (take('[')) {
            auto index = std::get<Int>(expression(depth + 1));
            require(take(']'));
            const auto& a = *std::get<ArrayRef>(value);
            require(index >= 0 && std::size_t(index) < a.size());
            value = Int(a[index]);
        }
        return value;
    }

public:
    explicit Interpreter(Text source) : input(source) {}

    std::string run() {
        std::string output;
        while (true) {
            while (take('\n') || take(';')) {}
            if (input.empty()) return output;
            Text statement = identifier();
            if (statement == "let") {
                Text name = identifier();
                for (Text reserved : {"let", "bleed", "clot", "true", "false", "pulse",
                                      "fn", "return", "if", "else"}) require(name != reserved);
                require(take('='));
                require(variables.emplace(name, expression()).second);
            } else {
                require(statement == "bleed");
                emit(output, expression());
            }
            char separator = next();
            require(input.empty() || separator == ';' || separator == '\n');
        }
    }
};

std::string interpret(const char* path) {
    require(fs::is_regular_file(path));
    std::ifstream file(path, std::ios::binary | std::ios::ate);
    auto size = file.tellg();
    require(size > 0 && size <= std::streamoff(max_bytes));
    std::string source(std::size_t(size), ' ');
    file.seekg(0);
    require(bool(file.read(source.data(), size)));
    // Leave UTF-8 validation and universal newline decoding to the reference.
    for (unsigned char c : source) require(c < 128 && c != '\r');
    return Interpreter(source).run();
}

int delegate(int argc, char** argv) {
    std::error_code error;
    auto binary = fs::read_symlink("/proc/self/exe", error);
    if (error) {
        std::fprintf(stderr, "clot: cannot locate interpreter: %s\n", error.message().c_str());
        return 1;
    }
    auto script = (binary.parent_path().parent_path() / "clot").string();
    char python[] = "python3";
    std::vector<char*> args{python, script.data()};
    args.insert(args.end(), argv + 1, argv + argc);
    args.push_back(nullptr);
    execvp(python, args.data());
    std::perror("clot: cannot start python3");
    return 127;
}
}  // namespace

int main(int argc, char** argv) {
    if (argc != 3 || Text(argv[1]) != "run" || argv[2][0] == '-') return delegate(argc, argv);
    std::string output;
    try {
        output = interpret(argv[2]);
    } catch (const Fallback&) {
        return delegate(argc, argv);
    } catch (const std::exception&) {
        // Includes type mismatches, failed allocations and file errors.
        return delegate(argc, argv);
    }
    // Never commit a partial program's output and then run the program again.
    if (std::fwrite(output.data(), 1, output.size(), stdout) != output.size()) return 1;
    return std::fflush(stdout) == 0 ? 0 : 1;
}
