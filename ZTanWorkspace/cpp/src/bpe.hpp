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
        std::vector<std::array<int, 3>> merges = {};
        // 预先分配内存
        merges.reserve(target_vocab_size - next_id);

        while(next_id < target_vocab_size) {
            // 先检查
            if (headq.empty()) break;
            // 先取堆顶
            Entry top_pair_candidate = headq.top();
            // 惰性判断 统计真实频率
            int write = top_pair_candidate.start;
            // 统计 positions 索引
            for (int i = top_pair_candidate.start; i < top_pair_candidate.start + top_pair_candidate.frequency; ++i) {
                int p = positions[i];
                if (tokens[p] == top_pair_candidate.a && tokens[p + 1] == top_pair_candidate.b)
                    positions[write++] = p;
            }
            int real_frequency = write - top_pair_candidate.start;
            if (real_frequency == 0) {
                headq.pop();
            } else if (top_pair_candidate.frequency > real_frequency) {
                headq.pop();
                top_pair_candidate.frequency = real_frequency;
                headq.push(top_pair_candidate);
            } else {
                // 得到最高频率的 pair
                merge(top_pair_candidate, next_id);
                merges.push_back({
                    top_pair_candidate.a,
                    top_pair_candidate.b, next_id});
                headq.pop();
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

    public: void merge(const Entry& entry, int new_id) {

        // 先全部合并、统计边界
        // 知道最多产生多少个 edge，却不知道最终有多少个有效的 edge
        // reserve() 提前分配内存，同时允许通过 push_back() 自然地填写元素
        // 这样我就不用初始化一个奇怪的值
        std::vector<int> edges;
        edges.reserve(entry.frequency * 2);
        for(int i = entry.start; i < entry.frequency + entry.start; i++) {
            int p = positions[i];
            if (tokens[p] != entry.a || tokens[p + 1] != entry.b)
                continue;
            // 假装合并 填充区间
            int l_b = p - widths[entry.a];
            int r_b = p + widths[entry.b];
            // 左闭右开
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
        std::vector<int> counts(2 * new_id + 1, 0);
        for (int p : edges) {
            int a = tokens[p];
            int b = tokens[p + 1];

            int key = a != new_id ? a : new_id + b;
            counts[key]++;
        }

        int positions_pointer = positions.size();
        std::vector<int> cursor = {};
        cursor.resize(2 * new_id + 1);
        for(int i = 0; i < counts.size(); i++) {
            cursor[i] = positions_pointer; // 使用 cursor 标注 start
            int f = counts[i];
            if(f == 0) continue;
            int a, b;
            if (i >= new_id) {
                b = i - new_id;
                a = new_id;
            } else {
                a = i;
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
            positions[cursor[key]++] = p;
        }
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
            if(f == 0) continue;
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
            positions[cursor[key]++] = i;
        }
    }
};
