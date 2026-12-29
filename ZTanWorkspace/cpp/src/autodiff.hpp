// ZTan 2026 12 29
#pragma once

#include "dual.hpp"
#include <vector>
#include <algorithm>
#include <stdexcept>

// 统一自动微分接口、工作内存管理
class AutoDiff {
public:
    template<typename F>
    static void gradient_into(
        F&& f,
        const std::vector<double>& x,
        std::vector<double>& grad,
        std::vector<Dual>& variables
    ){
        // 先验证维度
        if(x.size() != variables.size() || x.size() != grad.size())
            throw std::runtime_error("Different dimensions");
        // 循环融合的前提是满足数据依赖关系
        std::copy(x.begin(), x.end(), variables.begin());
        // 求偏导数的定义就是“把其他所有变量当成常数（导数为 0）
        // 只对当前第 i 个变量求导（导数为 1）
        for(std::size_t i = 0; i < x.size(); i++) {
            variables[i].derivative = 1.0; // 设置本轮偏导对象的导数为 1
            grad[i] = f(variables).derivative; // 调用一次前向损失函数，提取精确偏导数
            variables[i].derivative = 0; // 重新变为常数项
        }
    }

    template<typename F>
    static std::vector<double> gradient(
        F&& f, // 前向损失函数 输入多个常数输出一个损失值
        const std::vector<double>& x
    ){
        const std::size_t n = x.size();
        std::vector<double> grad(n, 0.0);
        // 利用 Dual(double value, double derivative = 0.0) 的隐式转换，从输入 x 构造 Dual 向量
        std::vector<Dual> variables(x.begin(), x.end());
        gradient_into(f, x, grad, variables);
        return grad;
    }
};