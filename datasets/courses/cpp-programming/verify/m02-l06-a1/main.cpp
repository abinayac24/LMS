#include <iomanip>
#include <iostream>
#include <string>

int main() {
    constexpr double price_per_litre = 102.50;

    std::string driver;
    double distance_km = 0.0;
    double fuel_litres = 0.0;
    std::cin >> driver >> distance_km >> fuel_litres;

    double km_per_litre = distance_km / fuel_litres;
    double litres_per_100 = fuel_litres / distance_km * 100.0;
    double cost = fuel_litres * price_per_litre;
    const char* rating = km_per_litre >= 15 ? "Efficient" : (km_per_litre >= 10 ? "Average" : "Poor");

    std::cout << std::fixed << std::setprecision(2);
    std::cout << "Driver:        " << driver << '\n';
    std::cout << "Distance (km): " << std::setw(8) << distance_km << '\n';
    std::cout << "Fuel (L):      " << std::setw(8) << fuel_litres << '\n';
    std::cout << "km per litre:  " << std::setw(8) << km_per_litre << '\n';
    std::cout << "L per 100 km:  " << std::setw(8) << litres_per_100 << '\n';
    std::cout << "Fuel cost:     " << std::setw(8) << cost << '\n';
    std::cout << "Rating:        " << rating << '\n';
}
