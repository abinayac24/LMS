## Learning objectives

By the end of this lesson you will be able to:

- parse and format in-memory strings using `std::istringstream` and `std::ostringstream`,
- parse structured CSV/TSV files cleanly with error handling per record,
- build formatted tabular reports using `<iomanip>` (`setw`, `left`, `right`, `fixed`, `setprecision`).

## In-memory streams (<sstream>)

`std::istringstream` treats a `std::string` like an input stream, making it easy to read a whole line with `std::getline(file, line)` and then tokenize fields from that line independently. Separating line reading from line parsing prevents one malformed line from desynchronizing all following lines!

`std::ostringstream` builds complex formatted text in memory before writing to a file, socket, or log.

## Real-world application and common mistakes

Data importers, ETL tools, and financial batch loaders read line-by-line with `std::getline`, parse each line in an `istringstream`, log malformed rows with their line numbers, and write clean reports via `ofstream`. Using `std::ostringstream` lets libraries construct complex formatted diagnostics or SQL/JSON fragments in memory before emitting them atomically to logs or files.

Avoid `std::setw` persistence assumptions: `setw(n)` applies only to the **very next** output field, whereas `std::left`, `std::fixed`, and `std::setprecision` stay active until changed. Also remember that writing raw C++ structs directly in binary mode (`write(reinterpret_cast<const char*>(&r), sizeof(r))`) is only safe for trivially copyable types on the same architecture — never dump structs containing `std::string` or pointers directly to disk! For cross-platform binary protocols, serialize fixed-width integers (`std::int32_t`, `std::uint64_t`) in an explicit byte order such as big-endian network order.

#### Example: Line-oriented CSV parsing and binary record round-trip

```cpp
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
```

Expected output:

```text
Sensor #101 ->  22.50 C
Sensor #102 ->  24.75 C
Sensor #103 ->  19.25 C
```

Parses CSV lines with `istringstream` + `getline(row, field, ',')`, serializes fixed trivially-copyable structs to binary, and reads them back.
