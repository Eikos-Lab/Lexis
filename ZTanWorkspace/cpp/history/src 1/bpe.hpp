//// ZTan 2026 12 17
//// ZTan 2026 12 24
//#pragma once
//#include "src/entry.hpp"
//#include <iostream>
//#include <queue>
//#include <utility>
//#include <vector>
//
//
//class BPE {
//
//    // 连续内存存储
//    std::vector<int> tokens = {};
//
//    // 连续内存中发生 merge 之后变成新值不 pop 而是都存储为新值
//    // 我们也不做 this->before->next = this->next; this->next->before = this->before;
//    // 而是让 merge 的 target pair 的宽度加 1
//    // 遍历的时候不会不会打乱前后顺序 也不会多理解一个新值 也不用 pop 或者是链表结构
//    std::vector<int> widths = {};
//
//    // 词表初始大小
//    int vocab_size = 0;
//
//    // positions 起始位置指针
//    std::vector<int> cursor = {};
//
//    // 从初始 vocab_size 开始自增
//    int next_id = 0;
//
//    // 优先队列存储频率信息 方便拿到频率最大的一组
//    // Entry: int frequency, a, b, start;
//    std::priority_queue<Entry> headq = {};
//
//    // 计数排序（Counting Sort）
//    // 顺序存储所有 pair 的索引
//    // 只在 entry 里面存储 start 以及 size(frequency) 最后在这里查找
//    std::vector<int> positions = {};
//
//    // 统一边界 在预处理的时候记录的 BOUNDARY
//    // 之后可以通过预先记录的索引恢复文档边界和预分词边界
//    static constexpr int BOUNDARY = -1;
//
//public:
//    BPE(const std::vector<int> &tokens, int vocab_size)
//        : tokens(tokens),
//          next_id(vocab_size), /// 字节级 tokenizer 从 0 开始 size 正好是 new_id
//          vocab_size(vocab_size)
//    {
//        for (int i = 0; i < tokens.size(); i++)
//            widths.push_back(1);
//        pair_frequency_init();
//    }
//
//
//    // 返回 merges list[list[pair.x, pair.y, new_id]]
////    std::vector<std::vector<int>> train(int target_vocab_size) {
////
////    }
//
//
//    std::priority_queue<Entry> get_pair_freq() {
//        return headq;
//    }
//
//    std::vector<int> get_tokens() {
//        return tokens;
//    }
//
//    std::vector<int> get_widths() {
//        return widths;
//    }
//
//    std::vector<int> get_positions() {
//        return positions;
//    }
//
//private:
//    void pop(int a, int b, int idx) {
//        int idx_rp = a * vocab_size + b; // 得到存储索引起始位置
//        while(positions[idx_rp++] != idx + 1); // 移动指针到需要删除的索引位置
//        positions[idx_rp] = -1; // “删除”该索引
//    }
//
//    void add(std::vector<int>& new_pair, int related_token, int idx, bool is_before, int max_id_plus) {
//        int p = related_token * (vocab_size + 1);
//        while(new_pair[p++] != max_id_plus);
//        new_pair[p] = is_before ? idx : -idx;
//    }
//    // 1 1 1 1 1 -> [2   2] 1  1  1 -> [2   2   2]  1   1
//    // 0 1 2 3   -> [0] [1] 2  3    -> [0] [1] [2]  3
//    // 假装合并，只是把对应值变为新值，然后增加这里的宽度，并在 widths 记录带状的起始位置
//    // 从规律上看应该是如果前一位的宽度为 1 那就记录此处的宽度++
//    // 如果不为 1 那就为前一位的宽度++ （这看起来是一个递归
//    // 对其他 pair 的频率影响上来说
//    // 如果有 left  必定更新 pair  旧-- 新++
//    // 如果有 right 如果不为相同值  旧-- 新++
//    // 旧的单独-- 新的一起++
//    // 理论上最多额外新 pair 为此情况：0, [1, 2], 3, [1, 2], 4, [1, 2], 5
//    // 上述情况 f = 3 最多互不相新 pair 数量为 6 == vocab_size 即最大值为 2 * vocab_size
//    // 最大索引数量为 vocab_size + 1
//    // 利用一维索引本来就代表 token id 然后通过索引正负性来判断在前还是在后 0 只能在前 初始化用 new_id + 1
//    // 以 vocab_size * (vocab_size + 1) 的方阵描述一轮 merge 的 new pair 频率
//    // 访问某一 token 的序列方式为
//    // new_pair[(vocab_size + 1) * token]
//    // 最少 pair 情况有几种考虑: 0, [1, 2], 0, [1, 2], 0, [1, 2], 0 /
//    //                        0, [1, 1], 0, [1, 1], 0, [1, 1], 0
//
//    //     *  r != b | r_n == b | else |  // 全重       // 半全重     // 半重       // 一般
//    //  is_d   一般       全重     半全重   // [2 2] 2 2 / [2 2] 2 1  / [1 2] 1 2  / [1 2] 1 3
//    //     *  r == a && r_n == b | else | // 增 3 3      增 3 2     减 2 1 增 3 3   减 2 1 增 4 1
//    // !is_d         半重           一般   //    (之后左侧会处理增加)
//
//    //     *  l != a | l_b == a | else |  // 全重       // 半全重     // 半重       // 一般
//    //  is_d   一般       全重     半全重   // 2 2 [2 2] / 1 2 [2 2] /  1 2 [1 2] / 3 2 [1 2]
//    //     *  l == b && l_b == a | else | // 增 3 3      增 2 3     减 2 1 增 3 3   减 2 1 增 2 4
//    // !is_d         半重           一般   //    (之后右侧会处理增加)
//    public: void merge(int a, int b, int f, int new_id) {
//        int idx = a * vocab_size + b;
//        int start = cursor[idx];
//        std::vector<int> new_pairs = {};
//        bool is_double_pair = (a == b);
//
//        for(int i = start; i <= f + start; i++) {
//            int left  = -1;
//            int p = positions[i];
//            int right = -1;
//            std::vector<int> new_pair(vocab_size * (vocab_size + 1), new_id + 1);
//
//            // 全重叠情况
//            if(tokens[p] == new_id)
//                continue;
//
//            // 假装合并
//            tokens[p] = tokens[p + 1] = new_id;
//
//            // 有 left
//            if(p - 1 > 0) {
//                left = tokens[p - 1];
//                if(is_double_pair) {
//                    if(left != a) {
//                        // 一般
//                        // 旧的 位于 p - 1 的 pair : (left, a) 移除对应的索引记录
//                        pop(a, left, p - 1);
//                        // 新的 位于 p - 1 的 pair : (left, new_id) 添加对应的索引记录
//                        add(new_pair, left, p - 1, true, new_id + 1);
//                    } else {
//                        // 全重、半全重
//                        i++;
//                        // 全重执行完毕 只需用必要条件区分半全重
//                        if(p + 3 > tokens.size() || tokens[p + 3] != b)
//                            // 旧的 位于 p - 1 的 pair : (left, a) 移除对应的索引记录
//                            pop(a, left, p - 1);
//                    }
//                } else {
//                    // 半重 一般 均需要--
//                    // 旧的 位于 p - 1 的 pair : (left, a) 移除对应的索引记录
//                    pop(a, left, p - 1);
//                    // 半重的操作已经完成 剩下用一个必要条件区分出一般来
//                    if(left != b) {
//                        // 一般
//                        // 新的 位于 p - 1 的 pair : (left, new_id) 添加对应的索引记录
//                       add(new_pair, left, p - 1, true, new_id + 1);
//                    }
//                }
//            }
//
//            // 有 right
//            if(p + 2 < tokens.size()) {
//                right = tokens[p + 2];
//                if(is_double_pair) {
//                    if(right != b) {
//                        // 一般
//                        // 旧的 位于 p + 1 的 pair : (b, right) 移除对应的索引记录
//                        pop(b, right, p + 1);
//                        // 新的 位于 p + 1 的 pair : (new_id, right) 添加对应的索引记录
//                        add(new_pair, right, p + 1, false, new_id + 1);
//                    } else {
//                        // 全重、半全重
//                        i++;
//                        // 全重执行完毕 只需用必要条件区分半全重
//                        if(p + 3 > tokens.size() || tokens[p + 3] != b)
//                            // 旧的 位于 p + 1 的 pair : (b, right) 移除对应的索引记录
//                            pop(b, right, p + 1);
//                    }
//                } else {
//                    // 半重 一般 均需要--
//                    // 旧的 位于 p + 1 的 pair : (b, right) 移除对应的索引记录
//                    pop(b, right, p + 1);
//                    // 半重的操作已经完成 剩下用一个必要条件区分出一般来
//                    if(right != a) {
//                        // 一般
//                        // 新的 位于 p + 1 的 pair : (new_id, right) 添加对应的索引记录
//                       add(new_pair, right, p + 1, false, new_id + 1);
//                    }
//                }
//            }
//        }
//
//        // new_pairs 统一入堆
////        for(int i = 0; i < new_pairs.size(); i += vocab_size + 1) {
////            int start = positions.size();
////            for(int j = i; j - i < vocab_size + 1; j++) {
////                if (new_pairs[j] == new_id + 1) continue;
////                positions.push_back(abs(new_pairs[j]));
////            }
////            int p = i;
////            if(new_pairs[p] >= 0) {
////                // 左侧
////                headq.push({i, new_id, int(positions.size()) - start, start});
////            } else {
////                headq.push({new_id, i, int(positions.size()) - start, start});
////            }
////        }
//
//    }
//    void pair_frequency_init() {
//        // 试设想这样一种连续存储的数据结构 : vocab_size * vocab_size 的矩阵
//        //     存储词表大小为 vocab_size 的所有 pair 的频率信息
//        // *  A   B   C   D ..
//        // A  AA  AB  AC  AD ..
//        // B  BA  BB  BC  BD ..
//        // C  CA  CB  CC  CD ..
//        // D  DA  DB  DC  DD ..
//        // :  :   :   :   :  *
//        // 最多 pair 情况：vocab_size * vocab_size (排列组合结果)
//        // 故 int counts[vocab_size * vocab_size] = {};
//        // 始词表大小就是类成员变量的 next_id
//        // 且 按照 A = 0, B = 1, ..
//        // 取 MN 的 value 索引公式为: M * vocab_size + N
//        // 故不需要遍历查找
//        // 对于连续索引存储不会浪费一点内存：
//        // positions[<---pair I.freq--->|<---pair II.freq--->|<---pair III.freq--->]
//        // cursor[pair I next available index, pair II next available index, ... ]
//        // 找到 MN pair 段的下一个可用索引公式为 cursor[M * vocab_size + N]
//        std::vector<int> counts(vocab_size * vocab_size, 0);
//        // pairwise 遍历
//        for (int i = 0; i < tokens.size() - 1; i++) {
//            int a = tokens[i];
//            int b = tokens[i + 1];
//            if(a == BOUNDARY) continue;
//            if(b == BOUNDARY) i += 2;
//            counts[a * vocab_size + b]++;
//        }
//        // 统一入堆
//        int positions_pointer = 0;
//        cursor.resize(vocab_size * vocab_size);
//        for(int i = 0; i < counts.size(); i++) {
//            cursor[i] = positions_pointer; // 使用 cursor 标注 start
//            int f = counts[i];
//            if(f == 0) continue;
//            int a = i / vocab_size;
//            int b = i % vocab_size;
//            headq.push({a, b, f, positions_pointer});
//            positions_pointer += f;
//        }
//        positions.resize(positions_pointer);
//        // 再次遍历 以频率为 size 填写连续索引存储
//        for (int i = 0; i < tokens.size() - 1; i++) {
//            // 提出 value
//            int a = tokens[i];
//            int b = tokens[i + 1];
//            if(a == BOUNDARY) continue;
//            if(b == BOUNDARY) i += 2;
//            int idx = a * vocab_size + b;
//            positions[cursor[idx]++] = i;
//        }
//    }
//};
