// ZTan 2026 12 17
// ZTan 2026 12 24
#pragma once
#include "src/entry.hpp"
#include <iostream>
#include <queue>
#include <utility>
#include <vector>
#include <algorithm>
#include <array>


class BPE {

    // 连续内存存储
    std::vector<int> tokens = {};

    // 连续内存中发生 merge 之后变成新值不 pop 而是都存储为新值
    // 我们也不做 this->before->next = this->next; this->next->before = this->before;
    // 而是让 merge 的 target pair 的宽度加 1
    // 遍历的时候不会不会打乱前后顺序 也不会多理解一个新值 也不用 pop 或者是链表结构
    std::vector<int> widths = {};

    // 词表初始大小
    int vocab_size = 0;

    // 从初始 vocab_size 开始自增
    int next_id = 0;

    // 优先队列存储频率信息 方便拿到频率最大的一组
    // Entry: int frequency, a, b, start;
    std::priority_queue<Entry> headq = {};

    // 计数排序（Counting Sort）
    // 顺序存储所有 pair 的索引
    // 只在 entry 里面存储 start 以及 size(frequency) 最后在这里查找
    std::vector<int> positions = {};

    // 统一边界 在预处理的时候记录的 BOUNDARY
    // 之后可以通过预先记录的索引恢复文档边界和预分词边界
    static constexpr int BOUNDARY = -1;

    // 复用临时内存
    // clear() 会将 size 归零，同时保留 capacity
    std::vector<int> edges = {};
    std::vector<int> counts = {};
    std::vector<int> cursor = {};
    std::vector<int> touched = {};

public:
    BPE(const std::vector<int> &tokens, int vocab_size)
        : tokens(tokens),
          next_id(vocab_size), /// 字节级 tokenizer 从 0 开始 size 正好是 new_id
          vocab_size(vocab_size)
    {
        widths.resize(vocab_size, 1);
        pair_frequency_init();
    }


    // 返回 merges list[list[pair.x, pair.y, new_id]]
    std::vector<std::array<int, 3>> train(int target_vocab_size) {
        // 输入检查
        if (target_vocab_size <= next_id)
            return {};

        std::vector<std::array<int, 3>> merges = {};
        merges.reserve(target_vocab_size - next_id);
        // 局部变量复用初始化
        int max_new_pair_num = 2 * target_vocab_size + 1;
        cursor.resize(max_new_pair_num); // 至少在训练结束时会用到的内存
        touched.reserve(max_new_pair_num); // touched 确定的“至少”情况是一轮最多可能产生的 new pair 数量
        counts.resize(max_new_pair_num);

        while(next_id < target_vocab_size) {
            // 先检查
            if (headq.empty()) break;
            // 先取堆顶立刻弹出 提前做 pop
            // 避免新插入的 new pair 成为堆顶 然后立马被 pop
            Entry top_pair_candidate = headq.top();
            headq.pop();
            // 立刻判断是不是需要处理的候选 初筛
            if (top_pair_candidate.frequency < 2)
                break;
            // 惰性判断 统计真实频率
            int write = top_pair_candidate.start;
            // 统计 positions 索引
            for (int i = top_pair_candidate.start; i < top_pair_candidate.start + top_pair_candidate.frequency; ++i) {
                int p = positions[i];
                if (tokens[p] == top_pair_candidate.a && tokens[p + 1] == top_pair_candidate.b)
                    positions[write++] = p;
            }
            int real_frequency = write - top_pair_candidate.start;
            // 真实频率不足 2 直接丢弃 没有后续的重复入堆策略
            if (real_frequency < 2)
                continue;
            if (top_pair_candidate.frequency > real_frequency) {
                top_pair_candidate.frequency = real_frequency;
                headq.push(top_pair_candidate);
            } else {
                // 得到最高频率的 pair
                merge(top_pair_candidate, next_id);
                merges.push_back({
                    top_pair_candidate.a,
                    top_pair_candidate.b, next_id});
                next_id++;
            }
        }
        return merges;
    }


    std::priority_queue<Entry> get_pair_freq() {
        return headq;
    }

    std::vector<int> get_tokens() {
        return tokens;
    }

    std::vector<int> get_widths() {
        return widths;
    }

    std::vector<int> get_positions() {
        return positions;
    }

private:

    void merge(const Entry& entry, int new_id) {

        // 先全部合并、统计边界
        // 知道最多产生多少个 edge，却不知道最终有多少个有效的 edge
        // reserve() 提前分配内存(init 已经分配过基于堆顶频率的内存分配)，同时允许通过 push_back() 自然地填写元素
        // 牺牲少量内存空间换取更低频率的内存重新分配
        // 而且这样我也不用初始化一个奇怪的值
        edges.clear();
        edges.reserve(entry.frequency * 2);
        for(int i = entry.start; i < entry.frequency + entry.start; i++) {
            int p = positions[i];
            if (tokens[p] != entry.a || tokens[p + 1] != entry.b)
                continue;

            // 用 width 找到受影响边界
            int l_b = p - widths[entry.a];
            int r_b = p + widths[entry.b];

            // 假装合并 填充区间 fill 左闭右开
            std::fill(
            tokens.begin() + (l_b + 1),
            tokens.begin() + (r_b + 1),
            new_id
            );

            if (l_b >= 0 && tokens[l_b] != BOUNDARY && (edges.empty() || edges.back() != l_b))
                    edges.push_back(l_b);
            if (r_b + 1 < tokens.size() && tokens[r_b + 1] != BOUNDARY && (edges.empty() || edges.back() != r_b))
                    edges.push_back(r_b);
        }

        // 计数排序
        // 读取边界 统计频率
        touched.clear();
        for (int p : edges) {
            int a = tokens[p];
            int b = tokens[p + 1];

            int key = a != new_id ? a : new_id + b;

            // Touched List（记录被访问过的索引）
            // 在训练后期，很多合并实际只产生几十种甚至几种新 pair
            // 相当于在 counts 计数器的基础上加上一个直接省略了 if(counts[i] == 0) continue;
            // 这种遍历大量不必要的索引的操作
            if (counts[key]++ == 0)
                touched.push_back(key);
        }

        int positions_pointer = positions.size();
//        cursor.clear();
//        // init 已经分配了对于整个训练至少需要的内存空间
//        // 这里分配的只是避免在最后一轮中多合并出来的一部分新 pair
//        cursor.reserve(2 * new_id + 1);
        for (int key : touched) {
            int f = counts[key];
            if (f < 2) continue;
            cursor[key] = positions_pointer;
            int a, b;
            if (key >= new_id) {
                b = key - new_id;
                a = new_id;
            } else {
                a = key;
                b = new_id;
            }
            headq.push({a, b, f, positions_pointer});
            positions_pointer += f;
        }
        positions.resize(positions_pointer);
        // 再次遍历 填写连续索引存储
        for (int p : edges) {
            int a = tokens[p];
            int b = tokens[p + 1];

            int key = a != new_id ? a : new_id + b;
            if (counts[key] < 2)
                continue;
            positions[cursor[key]++] = p;
        }
        for (int key : touched)
            counts[key] = 0;
        widths.push_back(widths[entry.a] + widths[entry.b]);
    }
    void pair_frequency_init() {
        // 试设想这样一种连续存储的数据结构 : vocab_size * vocab_size 的矩阵
        //     存储词表大小为 vocab_size 的所有 pair 的频率信息
        // *  A   B   C   D ..
        // A  AA  AB  AC  AD ..
        // B  BA  BB  BC  BD ..
        // C  CA  CB  CC  CD ..
        // D  DA  DB  DC  DD ..
        // :  :   :   :   :  *
        // 最多 pair 情况：vocab_size * vocab_size (排列组合结果)
        // 故 int counts[vocab_size * vocab_size] = {};
        // 始词表大小就是类成员变量的 next_id
        // 且 按照 A = 0, B = 1, ..
        // 取 MN 的 value 索引公式为: M * vocab_size + N
        // 故不需要遍历查找
        // 对于连续索引存储不会浪费一点内存：
        // positions[<---pair I.freq--->|<---pair II.freq--->|<---pair III.freq--->]
        // cursor[pair I next available index, pair II next available index, ... ]
        // 找到 MN pair 段的下一个可用索引公式为 cursor[M * vocab_size + N]
        std::vector<int> counts(vocab_size * vocab_size, 0);
        // pairwise 遍历
        for (std::size_t i = 0; i + 1 < tokens.size(); i++) {
            int a = tokens[i];
            int b = tokens[i + 1];
            if(a == BOUNDARY) continue;
            if(b == BOUNDARY) continue;;
            counts[a * vocab_size + b]++;
        }
        // 统一入堆
        int positions_pointer = 0;
        std::vector<int> cursor = {};
        cursor.resize(vocab_size * vocab_size);
        for(int i = 0; i < counts.size(); i++) {
            cursor[i] = positions_pointer; // 使用 cursor 标注 start
            int f = counts[i];
            // 频率小于 2 的就不用入堆了
            if(f < 2) continue;
            int a = i / vocab_size;
            int b = i % vocab_size;
            headq.push({a, b, f, positions_pointer});
            positions_pointer += f;
        }
        positions.resize(positions_pointer);
        // 再次遍历 以频率为 size 填写连续索引存储
        for (int i = 0; i + 1 < tokens.size(); i++) {
            // 提出 value
            int a = tokens[i];
            int b = tokens[i + 1];
            if(a == BOUNDARY) continue;
            if(b == BOUNDARY) continue;
            int key = a * vocab_size + b;
            if (counts[key] < 2)
                continue;
            positions[cursor[key]++] = i;
        }
    }
};
