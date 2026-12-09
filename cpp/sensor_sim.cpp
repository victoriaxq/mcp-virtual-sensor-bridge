#include <iostream>
#include <string>
#include <map>
#include <random>
#include <sstream>
#include <iomanip>

struct Sensor {
    std::string id;
    std::string unit;
    double base_value;
    double noise_stddev;
    std::string fault_mode; // "HEALTHY", "NOISY", "FROZEN"
    double last_value;
};

// Helper simples para extrair valor de uma chave no formato "chave":"valor" ou "chave":numero
std::string extract_string(const std::string& json, const std::string& key) {
    std::string search = "\"" + key + "\":\"";
    size_t pos = json.find(search);
    if (pos == std::string::npos) return "";
    pos += search.length();
    size_t end = json.find("\"", pos);
    if (end == std::string::npos) return "";
    return json.substr(pos, end - pos);
}

double extract_number(const std::string& json, const std::string& key, double default_val) {
    std::string search = "\"" + key + "\":";
    size_t pos = json.find(search);
    if (pos == std::string::npos) return default_val;
    pos += search.length();
    try {
        return std::stod(json.substr(pos));
    } catch (...) {
        return default_val;
    }
}

int main() {
    // Gerador de ruído gaussiano determinístico (seed fixa para testes reproduzíveis)
    std::mt19937 rng(42);
    long long tick = 0;

    // Inicializa os 3 sensores virtuais
    std::map<std::string, Sensor> sensors = {
        {"temp_01",  {"temp_01",  "C",   24.0, 0.2,  "HEALTHY", 24.0}},
        {"lidar_01", {"lidar_01", "m",   5.0,  0.05, "HEALTHY", 5.0}},
        {"imu_01",   {"imu_01",   "m/s2", 9.81, 0.02, "HEALTHY", 9.81}}
    };

    auto compute_reading = [&](Sensor& s) -> double {
        if (s.fault_mode == "FROZEN") {
            return s.last_value; // Congela na última leitura (simula sensor travado)
        }
        double effective_noise = (s.fault_mode == "NOISY") ? s.noise_stddev * 10.0 : s.noise_stddev;
        std::normal_distribution<double> dist(0.0, effective_noise);
        // Pequena variação senoidal ligada ao tick para simular ambiente dinâmico
        double drift = 0.5 * std::sin(tick * 0.2);
        s.last_value = s.base_value + drift + dist(rng);
        return s.last_value;
    };

    std::string line;
    // Loop principal: lê 1 linha JSON do stdin e responde 1 linha JSON no stdout
    while (std::getline(std::cin, line)) {
        if (line.empty()) continue;

        std::string cmd = extract_string(line, "cmd");

        if (cmd == "READ") {
            std::string id = extract_string(line, "sensor_id");
            if (sensors.find(id) == sensors.end()) {
                std::cout << "{\"ok\":false,\"error\":\"Unknown sensor_id: " << id << "\"}" << std::endl;
                continue;
            }
            Sensor& s = sensors[id];
            double val = compute_reading(s);
            std::cout << std::fixed << std::setprecision(4)
                      << "{\"ok\":true"
                      << ",\"sensor_id\":\"" << s.id << "\""
                      << ",\"value\":" << val
                      << ",\"unit\":\"" << s.unit << "\""
                      << ",\"status\":\"" << s.fault_mode << "\""
                      << ",\"tick\":" << tick
                      << "}" << std::endl; // std::endl força o flush imediato do pipe!

        } else if (cmd == "CONFIG") {
            std::string id = extract_string(line, "sensor_id");
            if (sensors.find(id) == sensors.end()) {
                std::cout << "{\"ok\":false,\"error\":\"Unknown sensor_id: " << id << "\"}" << std::endl;
                continue;
            }
            Sensor& s = sensors[id];
            s.noise_stddev = extract_number(line, "noise", s.noise_stddev);
            std::string mode = extract_string(line, "fault_mode");
            if (!mode.empty()) {
                if (mode != "HEALTHY" && mode != "NOISY" && mode != "FROZEN") {
                    std::cout << "{\"ok\":false,\"error\":\"Invalid fault_mode: " << mode << "\"}" << std::endl;
                    continue;
                }
                s.fault_mode = mode;
            }
            std::cout << "{\"ok\":true,\"updated\":\"" << s.id << "\",\"status\":\"" << s.fault_mode << "\"}" << std::endl;

        } else if (cmd == "STEP") {
            int steps = static_cast<int>(extract_number(line, "steps", 1));
            if (steps < 1) steps = 1;
            tick += steps;
            std::cout << "{\"ok\":true,\"tick\":" << tick << "}" << std::endl;

        } else {
            std::cout << "{\"ok\":false,\"error\":\"Unknown cmd: " << cmd << "\"}" << std::endl;
        }
    }

    return 0;
}