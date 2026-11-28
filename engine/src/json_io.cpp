#include "json_io.hpp"
#include <sstream>
#include <cctype>
#include <algorithm>
#include <iomanip>
#include <stdexcept>

namespace {

enum class JsonType { Null, Bool, Number, String, Array, Object };

struct JsonValue {
    JsonType type = JsonType::Null;
    bool boolVal = false;
    double numVal = 0.0;
    std::string strVal;
    std::vector<JsonValue> arrVal;
    std::map<std::string, JsonValue> objVal;

    bool isNull() const { return type == JsonType::Null; }
    bool isBool() const { return type == JsonType::Bool; }
    bool isNumber() const { return type == JsonType::Number; }
    bool isString() const { return type == JsonType::String; }
    bool isArray() const { return type == JsonType::Array; }
    bool isObject() const { return type == JsonType::Object; }

    const JsonValue* find(const std::string& key) const {
        if (!isObject()) return nullptr;
        auto it = objVal.find(key);
        return (it != objVal.end()) ? &it->second : nullptr;
    }
};

class SimpleJsonParser {
public:
    explicit SimpleJsonParser(const std::string& src) : src_(src), pos_(0) {}

    bool parse(JsonValue& out, std::string& err) {
        skipWhitespace();
        try {
            out = parseValue();
            skipWhitespace();
            if (pos_ < src_.size()) {
                err = "Extra characters after JSON payload at position " + std::to_string(pos_);
                return false;
            }
            return true;
        } catch (const std::exception& e) {
            err = e.what();
            return false;
        }
    }

private:
    const std::string& src_;
    size_t pos_;

    void skipWhitespace() {
        while (pos_ < src_.size() && (std::isspace(static_cast<unsigned char>(src_[pos_])) || src_[pos_] == '\r')) {
            pos_++;
        }
    }

    char peek() {
        skipWhitespace();
        if (pos_ >= src_.size()) return '\0';
        return src_[pos_];
    }

    char get() {
        skipWhitespace();
        if (pos_ >= src_.size()) throw std::runtime_error("Unexpected end of input");
        return src_[pos_++];
    }

    JsonValue parseValue() {
        char c = peek();
        if (c == '{') return parseObject();
        if (c == '[') return parseArray();
        if (c == '"') return parseString();
        if (c == 't' || c == 'f') return parseBool();
        if (c == 'n') return parseNull();
        if (c == '-' || std::isdigit(static_cast<unsigned char>(c))) return parseNumber();
        throw std::runtime_error(std::string("Unexpected character: '") + c + "' at position " + std::to_string(pos_));
    }

    JsonValue parseObject() {
        get(); // consume '{'
        JsonValue val;
        val.type = JsonType::Object;
        if (peek() == '}') {
            get();
            return val;
        }
        while (true) {
            JsonValue k = parseString();
            if (peek() != ':') throw std::runtime_error("Expected ':' after key at position " + std::to_string(pos_));
            get(); // consume ':'
            JsonValue v = parseValue();
            val.objVal[k.strVal] = v;

            char next = peek();
            if (next == '}') {
                get();
                break;
            } else if (next == ',') {
                get();
            } else {
                throw std::runtime_error("Expected ',' or '}' in object at position " + std::to_string(pos_));
            }
        }
        return val;
    }

    JsonValue parseArray() {
        get(); // consume '['
        JsonValue val;
        val.type = JsonType::Array;
        if (peek() == ']') {
            get();
            return val;
        }
        while (true) {
            val.arrVal.push_back(parseValue());
            char next = peek();
            if (next == ']') {
                get();
                break;
            } else if (next == ',') {
                get();
            } else {
                throw std::runtime_error("Expected ',' or ']' in array at position " + std::to_string(pos_));
            }
        }
        return val;
    }

    JsonValue parseString() {
        if (get() != '"') throw std::runtime_error("Expected '\"' at position " + std::to_string(pos_ - 1));
        std::string s;
        while (pos_ < src_.size()) {
            char c = src_[pos_++];
            if (c == '"') {
                JsonValue val;
                val.type = JsonType::String;
                val.strVal = s;
                return val;
            }
            if (c == '\\') {
                if (pos_ >= src_.size()) throw std::runtime_error("Unterminated escape sequence");
                char esc = src_[pos_++];
                if (esc == '"') s += '"';
                else if (esc == '\\') s += '\\';
                else if (esc == '/') s += '/';
                else if (esc == 'b') s += '\b';
                else if (esc == 'f') s += '\f';
                else if (esc == 'n') s += '\n';
                else if (esc == 'r') s += '\r';
                else if (esc == 't') s += '\t';
                else s += esc;
            } else {
                s += c;
            }
        }
        throw std::runtime_error("Unterminated string");
    }

    JsonValue parseBool() {
        if (src_.compare(pos_, 4, "true") == 0) {
            pos_ += 4;
            JsonValue v; v.type = JsonType::Bool; v.boolVal = true;
            return v;
        }
        if (src_.compare(pos_, 5, "false") == 0) {
            pos_ += 5;
            JsonValue v; v.type = JsonType::Bool; v.boolVal = false;
            return v;
        }
        throw std::runtime_error("Invalid boolean at position " + std::to_string(pos_));
    }

    JsonValue parseNull() {
        if (src_.compare(pos_, 4, "null") == 0) {
            pos_ += 4;
            JsonValue v; v.type = JsonType::Null;
            return v;
        }
        throw std::runtime_error("Invalid null at position " + std::to_string(pos_));
    }

    JsonValue parseNumber() {
        size_t start = pos_;
        if (src_[pos_] == '-') pos_++;
        while (pos_ < src_.size() && std::isdigit(static_cast<unsigned char>(src_[pos_]))) pos_++;
        if (pos_ < src_.size() && src_[pos_] == '.') {
            pos_++;
            while (pos_ < src_.size() && std::isdigit(static_cast<unsigned char>(src_[pos_]))) pos_++;
        }
        if (pos_ < src_.size() && (src_[pos_] == 'e' || src_[pos_] == 'E')) {
            pos_++;
            if (pos_ < src_.size() && (src_[pos_] == '+' || src_[pos_] == '-')) pos_++;
            while (pos_ < src_.size() && std::isdigit(static_cast<unsigned char>(src_[pos_]))) pos_++;
        }
        std::string numStr = src_.substr(start, pos_ - start);
        JsonValue v;
        v.type = JsonType::Number;
        v.numVal = std::stod(numStr);
        return v;
    }
};

} // namespace

namespace JsonIO {

bool parseInput(const std::string& jsonStr, EngineInput& outInput, std::string& errorMsg) {
    SimpleJsonParser parser(jsonStr);
    JsonValue root;
    if (!parser.parse(root, errorMsg)) {
        return false;
    }
    if (!root.isObject()) {
        errorMsg = "Root JSON must be an object";
        return false;
    }

    // Required fields check & range validation
    auto vVal = root.find("version");
    if (!vVal || !vVal->isNumber()) { errorMsg = "Missing or invalid 'version'"; return false; }
    outInput.version = static_cast<int>(vVal->numVal);

    auto ticksVal = root.find("ticks");
    if (!ticksVal || !ticksVal->isNumber()) { errorMsg = "Missing or invalid 'ticks'"; return false; }
    outInput.ticks = static_cast<int>(ticksVal->numVal);
    if (outInput.ticks < 30 || outInput.ticks > 300) {
        errorMsg = "ticks must be between 30 and 300";
        return false;
    }

    auto tickSecVal = root.find("tickSeconds");
    outInput.tickSeconds = (tickSecVal && tickSecVal->isNumber()) ? static_cast<int>(tickSecVal->numVal) : 5;

    auto rkmVal = root.find("routeKm");
    if (!rkmVal || !rkmVal->isNumber()) { errorMsg = "Missing or invalid 'routeKm'"; return false; }
    outInput.routeKm = rkmVal->numVal;
    if (outInput.routeKm <= 0.0) { errorMsg = "routeKm must be positive"; return false; }

    auto seedVal = root.find("seed");
    if (!seedVal || !seedVal->isNumber()) { errorMsg = "Missing or invalid 'seed'"; return false; }
    outInput.seed = static_cast<uint64_t>(seedVal->numVal);

    auto maxAgeVal = root.find("maxAge");
    outInput.maxAge = (maxAgeVal && maxAgeVal->isNumber()) ? static_cast<int>(maxAgeVal->numVal) : 5;

    // Buses
    auto busesVal = root.find("buses");
    if (!busesVal || !busesVal->isArray()) { errorMsg = "Missing or invalid 'buses' array"; return false; }
    if (busesVal->arrVal.empty() || busesVal->arrVal.size() > 10) {
        errorMsg = "buses count must be between 1 and 10";
        return false;
    }
    outInput.buses.clear();
    for (const auto& b : busesVal->arrVal) {
        if (!b.isObject()) { errorMsg = "bus item must be an object"; return false; }
        auto idVal = b.find("id");
        if (!idVal || !idVal->isNumber()) { errorMsg = "bus 'id' required"; return false; }
        auto stVal = b.find("startTick");
        int st = (stVal && stVal->isNumber()) ? static_cast<int>(stVal->numVal) : 0;
        outInput.buses.push_back({ static_cast<uint16_t>(idVal->numVal), st });
    }

    // Link
    auto linkVal = root.find("link");
    if (!linkVal || !linkVal->isObject()) { errorMsg = "Missing or invalid 'link' object"; return false; }

    auto lossVal = linkVal->find("loss");
    if (!lossVal || !lossVal->isNumber()) { errorMsg = "link.loss required"; return false; }
    outInput.link.loss = lossVal->numVal;
    if (outInput.link.loss < 0.0 || outInput.link.loss > 0.60) {
        errorMsg = "link.loss must be between 0.0 and 0.60";
        return false;
    }

    auto delVal = linkVal->find("delayTicks");
    outInput.link.delayTicks = (delVal && delVal->isNumber()) ? static_cast<int>(delVal->numVal) : 2;
    if (outInput.link.delayTicks < 0 || outInput.link.delayTicks > 10) {
        errorMsg = "link.delayTicks must be between 0 and 10";
        return false;
    }

    auto jitVal = linkVal->find("jitterTicks");
    outInput.link.jitterTicks = (jitVal && jitVal->isNumber()) ? static_cast<int>(jitVal->numVal) : 3;
    if (outInput.link.jitterTicks < 0 || outInput.link.jitterTicks > 10) {
        errorMsg = "link.jitterTicks must be between 0 and 10";
        return false;
    }

    auto corrVal = linkVal->find("corrupt");
    outInput.link.corrupt = (corrVal && corrVal->isNumber()) ? corrVal->numVal : 0.0;
    if (outInput.link.corrupt < 0.0 || outInput.link.corrupt > 0.30) {
        errorMsg = "link.corrupt must be between 0.0 and 0.30";
        return false;
    }

    auto dupVal = linkVal->find("duplicate");
    outInput.link.duplicate = (dupVal && dupVal->isNumber()) ? dupVal->numVal : 0.0;
    if (outInput.link.duplicate < 0.0 || outInput.link.duplicate > 0.20) {
        errorMsg = "link.duplicate must be between 0.0 and 0.20";
        return false;
    }

    // Outage
    outInput.link.outage = { false, 0, 0 };
    auto outVal = linkVal->find("outage");
    if (outVal && outVal->isObject()) {
        auto enVal = outVal->find("enabled");
        outInput.link.outage.enabled = (enVal && enVal->isBool()) ? enVal->boolVal : false;
        auto sTick = outVal->find("startTick");
        outInput.link.outage.startTick = (sTick && sTick->isNumber()) ? static_cast<int>(sTick->numVal) : 0;
        auto eTick = outVal->find("endTick");
        outInput.link.outage.endTick = (eTick && eTick->isNumber()) ? static_cast<int>(eTick->numVal) : 0;
        if (outInput.link.outage.enabled && outInput.link.outage.startTick > outInput.link.outage.endTick) {
            errorMsg = "outage startTick must be <= endTick";
            return false;
        }
    }

    // Strategies
    auto stratsVal = root.find("strategies");
    if (stratsVal && stratsVal->isArray()) {
        outInput.strategies.clear();
        for (const auto& s : stratsVal->arrVal) {
            if (s.isString()) outInput.strategies.push_back(s.strVal);
        }
    } else {
        outInput.strategies = { "none", "inorder", "selective" };
    }

    return true;
}

std::string serializeOutput(const EngineOutput& output) {
    std::ostringstream ss;
    ss << std::fixed << std::setprecision(2);
    ss << "{\n";
    ss << "  \"version\": " << output.version << ",\n";
    ss << "  \"engine\": \"" << output.engine << "\",\n";
    ss << "  \"results\": {\n";

    bool firstBus = true;
    for (const auto& bPair : output.results) {
        if (!firstBus) ss << ",\n";
        firstBus = false;
        ss << "    \"" << bPair.first << "\": {\n";

        bool firstStrat = true;
        for (const auto& sPair : bPair.second) {
            if (!firstStrat) ss << ",\n";
            firstStrat = false;
            ss << "      \"" << sPair.first << "\": {\n";

            // shown array
            ss << "        \"shown\": [";
            for (size_t i = 0; i < sPair.second.shown.size(); ++i) {
                if (i > 0) ss << ", ";
                if (sPair.second.shown[i] < 0) ss << "null";
                else ss << sPair.second.shown[i];
            }
            ss << "],\n";

            // ageS array
            ss << "        \"ageS\": [";
            for (size_t i = 0; i < sPair.second.ageS.size(); ++i) {
                if (i > 0) ss << ", ";
                ss << sPair.second.ageS[i];
            }
            ss << "],\n";

            // metrics object
            const auto& m = sPair.second.metrics;
            ss << "        \"metrics\": {\n";
            ss << "          \"avgAgeS\": " << m.avgAgeS << ",\n";
            ss << "          \"maxAgeS\": " << m.maxAgeS << ",\n";
            ss << "          \"errorM\": " << m.errorM << ",\n";
            ss << "          \"deliveryPct\": " << m.deliveryPct << ",\n";
            ss << "          \"overhead\": " << m.overhead << "\n";
            ss << "        }\n";
            ss << "      }";
        }
        ss << "\n    }";
    }
    ss << "\n  },\n";

    // packets object
    ss << "  \"packets\": {\n";
    bool firstPktBus = true;
    for (const auto& pPair : output.packets) {
        if (!firstPktBus) ss << ",\n";
        firstPktBus = false;
        ss << "    \"" << pPair.first << "\": [\n";

        for (size_t i = 0; i < pPair.second.size(); ++i) {
            const auto& p = pPair.second[i];
            ss << "      {\"seq\": " << p.seq << ", \"sentTick\": " << p.sentTick << ", \"arrivalTick\": ";
            if (p.arrivalTick < 0) ss << "null";
            else ss << p.arrivalTick;
            ss << ", \"status\": \"" << p.status << "\"}";
            if (i + 1 < pPair.second.size()) ss << ",";
            ss << "\n";
        }
        ss << "    ]";
    }
    ss << "\n  }\n";
    ss << "}\n";

    return ss.str();
}

} // namespace JsonIO
