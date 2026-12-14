#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

struct SensorReading {
    std::int32_t id;
    double celsius;
};

int main() {
    std::string csv = "101,22.5\n102,24.75\n103,19.25\n";
    std::istringstream in_csv(csv);
    std::vector<SensorReading> readings;
    std::string line;

    while (std::getline(in_csv, line)) {
        std::istringstream row(line);
        std::string id_str, temp_str;
        if (std::getline(row, id_str, ',') && std::getline(row, temp_str)) {
            readings.push_back({std::stoi(id_str), std::stod(temp_str)});
        }
    }

    auto bin_path = std::filesystem::temp_directory_path() / "cpp101_sensors.bin";
    {
        std::ofstream bout(bin_path, std::ios::binary);
        for (const auto& r : readings) {
            bout.write(reinterpret_cast<const char*>(&r), sizeof(r));
        }
    }

    std::ifstream bin(bin_path, std::ios::binary);
    SensorReading rec{};
    std::cout << std::fixed << std::setprecision(2);
    while (bin.read(reinterpret_cast<char*>(&rec), sizeof(rec))) {
        std::cout << "Sensor #" << rec.id << " -> " << std::setw(6) << rec.celsius << " C\n";
    }
    bin.close();
    std::filesystem::remove(bin_path);
}
