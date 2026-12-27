// ZTan 2026 12 17
#pragma once

#include <tuple>
struct Entry {
    int frequency;
    int a, b;
    int start;

    Entry(int a, int b, int frequency, int start)
        : a(a),
          b(b),
          start(start),
          frequency(frequency)
        {}

    bool operator<(const Entry& other) const {
        return std::tie(frequency, a, b) < std::tie(other.frequency, other.a, other.b);
    }
};
