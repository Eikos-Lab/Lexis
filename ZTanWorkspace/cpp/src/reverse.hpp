// ZTan 2026 12 30
// 反向自动微分引擎
// 计算图、反向传播、反向求导运算符
#pragma once

#include <vector>
#include <cstddef>
#include <limits>
#include <stdexcept>
#include <cmath>

namespace reverse {

struct Node {
    double value; // 当前节点的计算结果
    double grad; // 最终输出对当前节点的偏导数

    int left; // 第一个输入节点的索引 (二元运算符左值)
    int right; // 第二个输入节点的索引 (二元运算符右值)

    double d_left; // 当前节点对第一个输入的局部偏导数
    double d_right; // 	当前节点对第二个输入的局部偏导数
};

class Tape {
private:
    std::vector<Node> nodes;

public:
    explicit Tape(std::size_t capacity = 0) {
        // 提前分配内存
        nodes.reserve(capacity);
    }

    // 创建一个独立输入变量
    int variable(double value) {
        return append(value, -1, -1, 0, 0);
    }

    // 记录一次计算
    int append(
        double value,
        int left,
        int right,
        double d_left,
        double d_right
    ){
        // 超过 int 可表示的索引范围时拒绝继续追加
        if (nodes.size() >= static_cast<std::size_t>(std::numeric_limits<int>::max()))
            throw std::overflow_error("Node index exceeds maximum int range");

        // 先排除负数（仅允许 -1），再安全转为 size_t 比较上界，避免 -1 隐式转为超大无符号数
        if (left < -1 || (left != -1 && static_cast<std::size_t>(left) >= nodes.size()))
            throw std::out_of_range("Left index out of range");
        if (right < -1 || (right != -1 && static_cast<std::size_t>(right) >= nodes.size()))
            throw std::out_of_range("Right index out of range");

        // 新节点的 grad 初始化为零
        nodes.push_back(Node{value, 0.0, left, right, d_left, d_right});
        return static_cast<int>(nodes.size() - 1);
    }

    // 从指定输出节点开始反向传播
    void backward(int output) {
        if (output < 0 || static_cast<std::size_t>(output) >= nodes.size())
            throw std::out_of_range("Output index out of range");

        // 清空历史梯度，防止多次调用 backward 时旧梯度残留累加
        for (auto& node : nodes)
            node.grad = 0.0;

        // 反向传播启动前，必须先把输出节点自身的梯度设成 1.0
        nodes[output].grad = 1.0;

        // 倒序遍历（天然拓扑逆序）
        for(int i = output; i >= 0; i--) {
            const Node &node = nodes[i];
            if (node.left != -1)
                nodes[node.left].grad += node.grad * node.d_left;
            if (node.right != -1)
                nodes[node.right].grad += node.grad * node.d_right;
        }
    }

    // 清空计算图，保留已分配容量
    void clear() {
        nodes.clear();
    }

    // 获取节点
    const Node& operator[](std::size_t i) const {
        return nodes.at(i);
    }

    std::size_t size() const {
        return nodes.size();
    }
};

// 轻量级句柄（Handle）
// 不直接保存 Node 指针
// 当 std::vector 容量不足，发生重新分配时，原来的元素地址可能全部失效
// 多个 Var 共享同一个 Tape，通过索引访问对应的节点
// 但只要我们仅在末尾追加节点，已有节点的索引依然有效
class Var {
private:
    Tape* tape_;
    int id_;

    Var(Tape& tape, int id)
        : tape_(&tape), id_(id) {}

public:
    static Var variable(Tape& tape, double value) {
        return Var(tape, tape.variable(value));
    }

    int id() const {
        return id_;
    }

    double value() const {
        return (*tape_)[id_].value;
    }

    double grad() const {
        return (*tape_)[id_].grad;
    }

    void backward() const {
        tape_->backward(id_);
    }

    static Var unary(
        const Var& x,
        double value,
        double derivative
    ){
        return Var(
            *x.tape_,
            x.tape_->append(
                value,
                x.id_, -1,
                derivative, 0.0
            )
        );
    }

    static Var binary(
        const Var& a,
        const Var& b,
        double value,
        double d_left,
        double d_right
    ){
        if (a.tape_ != b.tape_)
            throw std::invalid_argument(
                "Variables belong to different tapes"
            );

        return Var(
            *a.tape_,
            a.tape_->append(
                value,
                a.id_, b.id_,
                d_left, d_right
            )
        );
    }

    friend Var operator+(
        const Var& a,
        const Var& b
    ){
        // 记录这次计算
        return binary(a, b, a.value() + b.value(), 1.0, 1.0);
    }

    friend Var operator*(
        const Var& a,
        const Var& b
    ){
        // 记录这次计算
        return binary(a, b, a.value() * b.value(), b.value(), a.value());
    }

    // Var 与 double 的混合加法（只需记录单亲节点，常数不需要入图）
    friend Var operator+(const Var& a, double c) {
        return unary(a, a.value() + c, 1.0);
    }
    friend Var operator+(double c, const Var& b) {
        return b + c; // 满足交换律 直接交换
    }

    // Var 与 double 的混合减法
    friend Var operator-(const Var& a, double c) {
        return unary(a, a.value() - c, 1.0);
    }
    friend Var operator-(double c, const Var& b) {
        return unary(b, c - b.value(), -1.0);
    }

    // Var 与 double 的混合乘法
    friend Var operator*(const Var& a, double c) {
        return unary(a, a.value() * c, c);
    }
    friend Var operator*(double c, const Var& b) {
        return b * c; // 满足交换律 直接交换
    }

    // Var 与 Var 除法
    friend Var operator/(const Var& a, const Var& b) {
        if (b.value() == 0.0)
            throw std::domain_error("Division by zero");
        const double q = a.value() / b.value();
        // y = a / b  ->  dy_db = - a / b^2 = -q / b
        return binary(a, b, q, 1.0 / b.value(), -q / b.value());
    }

    // log2
    friend Var log2(const Var& x) {
        if (x.value() <= 0.0)
            throw std::domain_error("Logarithm of non-positive value");
        // 一元右值为 -1 只填左值
        return unary(x, std::log2(x.value()), 1.0 / (x.value() * std::log(2.0)));
    }

    // 自然对数 ln(x)
    friend Var log(const Var& x) {
        if (x.value() <= 0.0)
            throw std::domain_error("Logarithm of non-positive value");
        // 一元右值为 -1 只填左值
        return unary(x, std::log(x.value()), 1.0 / x.value());
    }

    // 三角函数 sin(x)
    friend Var sin(const Var& x) {
        // 一元右值为 -1 只填左值
        return unary(x, std::sin(x.value()), std::cos(x.value()));
    }

    // 三角函数 cos(x)
    friend Var cos(const Var& x) {
        // 一元右值为 -1 只填左值
        return unary(x, std::cos(x.value()), -std::sin(x.value()));
    }

    // 开根号
    friend Var sqrt(const Var& x) { // x^1/2 -> 1/2x^-1/2
        if (x.value() < 0.0)
            throw std::domain_error("Square root of negative value");
        const double s = std::sqrt(x.value());
        if (s == 0.0)
            throw std::domain_error("Derivative of sqrt at zero is undefined");
        // 一元右值为 -1 只填左值
        return unary(x, s, 1.0 / (2.0 * s));
    }

    // 指数 混合 double
    friend Var pow(const Var& x, double exponent) { // x^1/2 -> 1/2x^-1/2
        if (exponent == 0.0)
            return unary(x, 1.0, 0.0);
        if (x.value() == 0.0 && exponent < 1.0)
            throw std::domain_error("Singular power at zero");
        if (x.value() < 0.0 && exponent != std::trunc(exponent))
            throw std::domain_error(
                "Non-integer power of negative base"
            );
        return unary(
            x,
            std::pow(x.value(), exponent),
            exponent * std::pow(x.value(), exponent - 1.0)
        );
    }
    // Var - Var 减法
    friend Var operator-(const Var& a, const Var& b) {
        return binary(a, b, a.value() - b.value(), 1.0, -1.0);
    }

    // 一元负号 -Var
    friend Var operator-(const Var& x) {
        return unary(x, -x.value(), -1.0);
    }

    // Var / double 混合除法
    friend Var operator/(const Var& a, double c) {
        if (c == 0.0)
            throw std::domain_error("Division by zero");
        return unary(a, a.value() / c, 1.0 / c);
    }

    // double / Var 混合除法（y = c / b -> dy_db = -c / b^2 = -q / b）
    friend Var operator/(double c, const Var& b) {
        if (b.value() == 0.0)
            throw std::domain_error("Division by zero");
        const double q = c / b.value();
        return unary(b, q, -q / b.value());
    }

    // 指数函数 exp(x) -> e^x
    friend Var exp(const Var& x) {
        const double e = std::exp(x.value());
        return unary(x, e, e);
    }

    // 复合赋值运算符
    Var& operator+=(const Var& rhs) { *this = *this + rhs; return *this; }
    Var& operator+=(double rhs)     { *this = *this + rhs; return *this; }

    Var& operator-=(const Var& rhs) { *this = *this - rhs; return *this; }
    Var& operator-=(double rhs)     { *this = *this - rhs; return *this; }

    Var& operator*=(const Var& rhs) { *this = *this * rhs; return *this; }
    Var& operator*=(double rhs)     { *this = *this * rhs; return *this; }

    Var& operator/=(const Var& rhs) { *this = *this / rhs; return *this; }
    Var& operator/=(double rhs)     { *this = *this / rhs; return *this; }

    // 比较运算符
    friend bool operator<(const Var& a, const Var& b)   { return a.value() < b.value(); }
    friend bool operator<(const Var& a, double c)       { return a.value() < c; }
    friend bool operator<(double c, const Var& b)       { return c < b.value(); }

    friend bool operator>(const Var& a, const Var& b)   { return a.value() > b.value(); }
    friend bool operator>(const Var& a, double c)       { return a.value() > c; }
    friend bool operator>(double c, const Var& b)       { return c > b.value(); }

    friend bool operator<=(const Var& a, const Var& b)  { return a.value() <= b.value(); }
    friend bool operator<=(const Var& a, double c)      { return a.value() <= c; }
    friend bool operator<=(double c, const Var& b)      { return c <= b.value(); }

    friend bool operator>=(const Var& a, const Var& b)  { return a.value() >= b.value(); }
    friend bool operator>=(const Var& a, double c)      { return a.value() >= c; }
    friend bool operator>=(double c, const Var& b)      { return c >= b.value(); }



};

} // namespace reverse
