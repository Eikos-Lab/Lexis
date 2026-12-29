// ZTan 2026 12 29
// HMW zuibangla!!!!
#pragma once

#include "autodiff.hpp"
#include <vector>
#include <algorithm>
#include <cmath>
#include <utility>
#include <stdexcept>

// 优化算法、线搜索、梯度检查
class GD {
public:
    enum class Method {
        Forward,
        Central
    };
    enum class Step {
        Fixed,
        Armijo
    };
    struct Result {
        std::vector<double> x;
        double gradient_norm; // 最终返回位置的梯度无穷范数 最大偏导数
        std::size_t iterations; // 实际完成的参数更新次数
        std::size_t evaluations; // 目标函数实际调用次数
        bool converged;
    };
    // 学习率搜索
    struct LineSearchResult {
        double alpha; // 最后搜索成功的学习率
        double value; // 搜索成功之后直接返回 f(x) 的值
    };
    // 梯度检查
    struct GradientCheckResult {
        bool passed; // 是否所有分量均通过
        double max_abs_error; // 绝对误差，适用于接近 0 的梯度
        double max_rel_error; // 相对误差，适用于梯度较大的情况
        std::size_t worst_index;
        std::size_t failed_count;
    };
private:
    template<Method method = Method::Central, typename F>
    static double gradient_impl(
        F&& f, // 左值右值引用，让接口同时接受左值与右值，避免不必要的复制。
        std::vector<double>& x,
        std::vector<double>& grad,
        double f_x,
        double delta = 1e-5
    ){
        double infinity_norm = 0.0;
        for(std::size_t i = 0; i < x.size(); i++) {
            const double original = x[i];
            // 自适应差分
            const double h = delta * std::max(1.0, std::abs(original));
            if constexpr (method == Method::Forward){
                x[i] += h;
                grad[i] = (f(x) - f_x) / h;
            } else {
                x[i] += h;
                const double right = f(x);
                x[i] = original - h;
                const double left = f(x);
                grad[i] = (right - left) / (2 * h);
            }
            infinity_norm = std::max(infinity_norm, std::abs(grad[i]));
            if (!std::isfinite(grad[i]))
                throw std::runtime_error("Non-finite gradient");
            x[i] = original;
        }
        return infinity_norm;
    }

    // 回溯线搜索 Armijo 条件
    template<typename F>
    static LineSearchResult backtracking(
        F&& f,
        const std::vector<double>& x,
        const std::vector<double>& grad,
        std::vector<double>& candidate,
        double f_x,
        double alpha = 1.0,
        double rho = 0.5,
        double c = 1e-4
    ){
        double grad_squared = 0.0;
        for(double g : grad)
            grad_squared += g * g;
        for(std::size_t i = 0; i < 50; ++i) {
            for(std::size_t j = 0; j < candidate.size(); j++)
                candidate[j] = x[j] - alpha * grad[j];
            const double f_candidate = f(candidate);
            if (std::isfinite(f_candidate) && f_candidate <= f_x - c * alpha * grad_squared)
                return {alpha, f_candidate};
            alpha *= rho;
        }
        throw std::runtime_error("Armijo line search failed");
    }

    template<
            Step step,
            bool needs_base_value,
            typename F,
            typename G
        >
    static Result minimize_impl(
        F&& f,
        G&& gradient_fn,
        std::vector<double> x,
        double learning_rate,
        std::size_t max_iterations,
        double tolerance
    ) {
        std::vector<double> grad(x.size());
        std::size_t evaluations = 0;
        auto evaluate = [&](const std::vector<double>& p) {
            ++evaluations;
            return f(p);
        };
        std::size_t i = 0;
        double norm;
        double f_x = 0.0;
        if constexpr (needs_base_value || step == Step::Armijo)
            f_x = evaluate(x);
        std::vector<double> candidate;
        if constexpr (step == Step::Armijo)
            candidate.resize(x.size());
        while(true) {
            norm = gradient_fn(evaluate, x, grad, f_x);
            if (norm < tolerance || i >= max_iterations)
                break;
            if constexpr (step == Step::Armijo) {
                // 回溯线搜索
                auto [alpha, value] = backtracking(evaluate, x, grad, candidate, f_x);
                x.swap(candidate);
                f_x = value;
            } else {
                // 固定步长
                for (std::size_t j = 0; j < x.size(); j++)
                    x[j] -= learning_rate * grad[j];
                if constexpr (needs_base_value)
                    f_x = evaluate(x);
            }
            i++;
        }
        return Result{
            std::move(x),
            norm,
            i,
            evaluations,
            norm < tolerance
        };
    }

public:
    template<
        Step step = Step::Armijo,
        typename F,
        typename G
    >
    static Result minimize_analytic(
        F&& f, // 目标优化函数
        G&& derivative, // 梯度函数
        std::vector<double> x,
        double learning_rate = 0.01,
        std::size_t max_iterations = 1000,
        double tolerance = 1e-6
    ){
        auto gradient_fn = [&](
            auto&,
            const std::vector<double>& x,
            std::vector<double>& grad,
            double
        ){
            derivative(x, grad);
            if (grad.size() != x.size())
                throw std::invalid_argument(
                    "Gradient size mismatch"
                );
            double norm = 0.0;
            for (double g : grad) {
                if (!std::isfinite(g))
                    throw std::runtime_error(
                        "Non-finite gradient"
                    );
                norm = std::max(norm, std::abs(g));
            }
            return norm;
        };
        return minimize_impl<step, false>(
            f,
            gradient_fn,
            std::move(x),
            learning_rate,
            max_iterations,
            tolerance
        );
    }

    template<
        Method method = Method::Central,
        Step step = Step::Armijo,
        typename F
    >
    static Result minimize(
        F&& f,
        std::vector<double> x,
        double learning_rate = 0.01,
        std::size_t max_iterations = 1000,
        double tolerance = 1e-6 // Infinity Norm 无穷范数的容忍误差
    ){
        auto gradient_fn = [](
            auto& evaluate,
            std::vector<double>& x,
            std::vector<double>& grad,
            double f_x
        ){
            return gradient_impl<method>(
                evaluate, x, grad, f_x
            );
        };

        return minimize_impl<
            step,
            method == Method::Forward
        >(
            f,
            gradient_fn,
            std::move(x),
            learning_rate,
            max_iterations,
            tolerance
        );
    }

    template<Method method = Method::Central, typename F>
    static std::vector<double> gradient(
        F&& f,
        std::vector<double> x,
        double delta = 1e-5
    ){
        std::vector<double> grad(x.size());
        double f_x = 0.0;
        if constexpr (method == Method::Forward)
            f_x = f(x);
        gradient_impl<method>(f, x, grad, f_x, delta);
        return grad;
    }

    template<typename F, typename G>
    static GradientCheckResult check_gradient(
        F&& f,
        G&& derivative,
        const std::vector<double>& x,
        double delta = 1e-5,
        double atol = 1e-7,
        double rtol = 1e-5
    ){
        // 直接使用中心差分作为数值参考
        const auto numerical = gradient<Method::Central>(
            f, x, delta
        ); // 得到差分梯度
        std::vector<double> analytical(x.size()); // grad
        derivative(x, analytical); // 得到解析梯度
        if (analytical.size() != x.size()) // 梯度维度检查
            throw std::invalid_argument("Gradient size mismatch");

        double max_abs_error = 0.0; // 绝对误差，适用于接近 0 的梯度
        double max_rel_error = 0.0; // 相对误差，适用于梯度较大的情况 相当于返回较大值的误差所占百分比
        std::size_t worst_index = 0; // 最大绝对误差对应的下标
        std::size_t failed_count = 0;
        for(int i = 0; i < numerical.size(); i++) {
            double a = numerical[i];
            double b = analytical[i];
            if (!std::isfinite(b))
                throw std::runtime_error("Non-finite gradient");
            double scale = std::max(abs(a), abs(b));
            double abs_error = abs(a - b);
            const double rel_error = scale == 0.0 ? 0.0 : abs_error / scale;
            if(abs_error > max_abs_error) {
                max_abs_error = abs_error;
                worst_index = i;
            }
            max_rel_error = std::max(rel_error, max_rel_error);
            const bool passed = abs_error <= atol + rtol * scale;
            if (!passed)
                failed_count++;
        }

        return {
            failed_count == 0, // 是否所有分量均通过
            max_abs_error, // 绝对误差，适用于接近 0 的梯度
            max_rel_error, // 相对误差，适用于梯度较大的情况 相当于返回较大值的误差所占百分比
            worst_index, // 最大绝对误差对应的下标
            failed_count
        };
    }

    // 自动微分
    template<Step step = Step::Armijo, typename F>
    static Result minimize_auto(
        F&& f,
        std::vector<double> x,
        double learning_rate = 0.01,
        std::size_t max_iterations = 1000,
        double tolerance = 1e-6
    ){
        std::vector<Dual> variables(x.begin(), x.end());

        auto derivative = [&](
            const std::vector<double>& x,
            std::vector<double>& grad
        ){
            AutoDiff::gradient_into(f, x, grad, variables);
        };

        return minimize_analytic<step>(
            f,
            derivative,
            std::move(x),
            learning_rate,
            max_iterations,
            tolerance
        );
    }
};











