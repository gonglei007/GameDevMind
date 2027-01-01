#include <array>
#include <iostream>
#include <numeric>
#if defined(USE_SPAN)
#include <span>
#if !defined(__cpp_lib_span) || __cpp_lib_span < 202002L
#error PROBE_SPAN_MISSING
#endif
int damage(std::span<const int> hits) {
    return std::accumulate(hits.begin(), hits.end(), 0);
}
#else
template<class T>
int damage(const T& hits) {
    return std::accumulate(hits.begin(), hits.end(), 0);
}
#endif

int main() {
    const std::array<int, 3> hits{2, 0, 5};
    const std::array<int, 0> empty{};
    std::cout << damage(hits) << ',' << damage(empty) << '\n';
}
