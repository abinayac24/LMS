#include <iomanip>
#include <iostream>
#include <memory>
#include <string>
#include <vector>

class Employee {
public:
    explicit Employee(std::string name) : name_(std::move(name)) {}
    virtual ~Employee() = default;
    const std::string& name() const { return name_; }
    virtual double monthly_pay() const = 0;
private:
    std::string name_;
};

class SalariedEmployee final : public Employee {
public:
    SalariedEmployee(std::string n, double salary) : Employee(std::move(n)), salary_(salary) {}
    double monthly_pay() const override { return salary_; }
private:
    double salary_;
};

class HourlyEmployee final : public Employee {
public:
    HourlyEmployee(std::string n, double rate, double hours)
        : Employee(std::move(n)), rate_(rate), hours_(hours) {}
    double monthly_pay() const override { return rate_ * hours_; }
private:
    double rate_, hours_;
};

int main() {
    std::vector<std::unique_ptr<Employee>> staff;
    staff.push_back(std::make_unique<SalariedEmployee>("Ananya", 6500.0));
    staff.push_back(std::make_unique<HourlyEmployee>("Kiran", 45.0, 120.0));

    std::cout << std::fixed << std::setprecision(2);
    double total = 0.0;
    for (const auto& e : staff) {
        double pay = e->monthly_pay();
        total += pay;
        std::cout << e->name() << ": " << pay << '\n';
    }
    std::cout << "Total payroll: " << total << '\n';
}
