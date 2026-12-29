// ZTan 2026 12 29
#pragma once

#include <stdexcept>
#include <cmath>

// 自动微分（Automatic Differentiation）最核心的威力是
// 只需要像写普通数学公式一样写一遍前向损失函数
// 完全不用自己手推偏导公式，也不用调数值差分的 delta
// 把 Dual 传进去跑一遍，就能直接拿到机器精度级别（零近似误差）的精确偏导数

// 对偶数、前向求导运算符
struct Dual {
    double value; // 实部 当前变量或表达式的函数值
    double derivative; // 对偶部 自变量的一阶导数值

    Dual(double value, double derivative = 0.0)
        : value(value), derivative(derivative) {}
    Dual() = default;

    // + - * /
    // - += -= *= /=
    // sin() cos() exp() ln() log2() sqrt() pow()
    // < > <= >=

    // 用没有标记 explicit 的构造函数 编译器能够将其他类型隐式转换成 Dual 类型
    // Dual x(3.0, 1.0);  auto b = x + 5.0;
    friend Dual operator+(
        const Dual& a,
        const Dual& b
    ){
        return {
            a.value + b.value,
            a.derivative + b.derivative
        };
    }
    friend Dual operator-(
        const Dual& a,
        const Dual& b
    ){
        return {
            a.value - b.value,
            a.derivative - b.derivative
        };
    }
    friend Dual operator-(
        const Dual& x
    ){
        return {
            -x.value,
            -x.derivative,
        };
    }
    friend Dual operator*(
        const Dual& a,
        const Dual& b
    ){
        return {
            a.value * b.value,
            a.value * b.derivative + a.derivative * b.value
        };
    }
    friend Dual operator/(
        const Dual& a,
        const Dual& b
    ){
        // 为了避免上导-下导除以分母平方中的平方带来的可能的 double 溢出
        // 所以上下同时约掉分母一次再计算
        if (b.value == 0.0)
            throw std::domain_error("Division by zero");
        const double q = a.value / b.value;
        return {
            q,
            (a.derivative - q * b.derivative) / b.value
        };
    }
    friend Dual sin(const Dual& x) {
        return {
            std::sin(x.value),
            std::cos(x.value) * x.derivative
        };
    }
    friend Dual cos(const Dual& x) {
        return {
            std::cos(x.value),
            -std::sin(x.value) * x.derivative
        };
    }
    friend Dual exp(const Dual& x) { // e^x
        double e = std::exp(x.value);
        return {
            e,
            e * x.derivative
        };
    }
    friend Dual log(const Dual& x) { // ln(u) -> u' / u
        if (x.value <= 0.0)
           throw std::domain_error("Logarithm of non-positive value");
        return {
           std::log(x.value),
           x.derivative / x.value
        };
    }
    friend Dual log2(const Dual& x) { // log2(u) -> u' / (u * ln2) 用换底公式求的
        if (x.value <= 0.0)
           throw std::domain_error("Logarithm of non-positive value");
        return {
           std::log2(x.value),
           x.derivative / (x.value * std::log(2.0))
        };
    }
    friend Dual sqrt(const Dual& x) {
        if (x.value < 0.0)
            throw std::domain_error("Square root of negative value");
        const double s = std::sqrt(x.value);
        if (s == 0.0)
            throw std::domain_error("Derivative of sqrt at zero is undefined");
        return {
            s,
            x.derivative / (2.0 * s)
        };
    }
    friend Dual pow(const Dual& x, double exponent) {
        if (exponent == 0.0) return {1.0, 0.0};
        if (x.value == 0.0 && exponent < 1.0) throw std::domain_error("Singular power at zero");
        if (x.value < 0.0 && exponent != std::trunc(exponent))
            throw std::domain_error(
                "Non-integer power of negative base"
            );
        return {
            std::pow(x.value, exponent),
            exponent * std::pow(x.value, exponent - 1.0)
                     * x.derivative
        };
    }
    Dual& operator+=(const Dual& rhs) {
        value += rhs.value;
        derivative += rhs.derivative;
        return *this;
    }
    Dual& operator-=(const Dual& rhs) {
        value -= rhs.value;
        derivative -= rhs.derivative;
        return *this;
    }
    Dual& operator*=(const Dual& rhs) {
        derivative = value * rhs.derivative + derivative * rhs.value;
        value *= rhs.value;
        return *this;
    }
    Dual& operator/=(const Dual& rhs) {
        *this = *this / rhs;
        return *this;
    }

    friend bool operator<(const Dual& a, const Dual& b)  { return a.value < b.value; }
    friend bool operator>(const Dual& a, const Dual& b)  { return a.value > b.value; }
    friend bool operator<=(const Dual& a, const Dual& b) { return a.value <= b.value; }
    friend bool operator>=(const Dual& a, const Dual& b) { return a.value >= b.value; }

};



















