//// ZTan 2026 12 17
//#pragma once
//
//#include "./linklist.hpp"
//#include <map>
//#include <set>
//#include <utility>
//#include <vector>
//#include <queue>
//#include <chrono>
//using Clock = std::chrono::steady_clock;
//
//
//inline void test() {
//    std::priority_queue<std::pair<int, std::pair<int, int>>> q = {};
//    q.push({730, {3, 5}});
//    q.push({450, {3, 5}});
//    std::cout << q.top().first << "\n";
//
//}
//
//
//class BPE {
//
//    Linklist linklist = {};
//
//    // 每一轮新元素
//    std::map<std::pair<int, int>, std::set<int>> pair_freq_map = {};
//    // 惰性删除 回退比较真实性
//    std::priority_queue<std::pair<size_t, std::pair<int, int>>> queue = {};
//
//    int next_id = 0;
//    // 统一边界 在预处理的时候记录每一个 BOUNDARY 的k v 对 之后可借此恢复
//    static constexpr int BOUNDARY = -1;
//
//public:
//
//    BPE(const std::vector<int> &tokens) : linklist(tokens) {
//        pair_frequency_init();
//    }
//
//    std::map<std::pair<int, int>, int>
//    train(int vocab_size, int target_vocab_size) {
//
//        next_id = vocab_size;
//        std::map<std::pair<int, int>, int> merges = {};
//
//        while (vocab_size < target_vocab_size && !queue.empty()) {
//
//            while (!queue.empty()) {
//                auto [frequency, candidate_pair] = queue.top();
//                auto it = pair_freq_map.find(candidate_pair);
//
//                if(it == pair_freq_map.end()) {
//                    queue.pop();
//                    continue;
//                }
//
//                if(it->second.size() < frequency) {
//                    queue.pop();
//                    if (it->second.size() > 1) {
//                        queue.push({it->second.size(), candidate_pair});
//                    }
//                    continue;
//                }
//
//                break;
//            }
//
//            if (queue.empty())
//                break;
//
//            auto it = queue.top();
//            std::pair<int, int> target_pair = it.second;
//            queue.pop();
////            std::cout << target_pair.first << " " << target_pair.second << "\n";
//
//            merge(target_pair, next_id);
//            merges[target_pair] = next_id;
//            next_id++;
//            vocab_size++;
//        }
//
//        return merges;
//    }
//
//    int max() {
//       return linklist.max();
//    }
//
//    std::vector<int> get_tokens() {
//        Node* t = linklist.get_head();
//        std::vector<int> list;
//        for(; t != nullptr; t = t->next) {
//            list.push_back(t->value);
//        }
//        return list;
//    }
//
//private:
//    void pair_frequency_init() {
//        for (Node *n = linklist.get_head(); n && n->next; n = n->next) {
//            if (n->value == BOUNDARY || n->next->value == BOUNDARY)
//                continue;
//            pair_freq_map[{n->value, n->next->value}].insert(n->key);
//        }
//
//        // 排除频率小于 1 的 pair
//        for(auto& p : pair_freq_map) {
//            if (p.second.size() > 1)
//                queue.push({ p.second.size(), p.first});
//        }
//    }
//
//    // 惰性删除 不影响频率队列 这里只减少不增加
//    void remove_position(std::pair<int, int> p, int key) {
//        auto it = pair_freq_map.find(p);
//        if (it == pair_freq_map.end())
//            return;
//        it->second.erase(key);
//        if (it->second.empty())
//            pair_freq_map.erase(it);
//    }
//
//    void merge(const std::pair<int, int> &target_pair, int new_id) {
//        // move 一整个需要处理的 pair 部分
//        auto positions = std::move(pair_freq_map.at(target_pair));
//        pair_freq_map.erase(target_pair);
//        std::set<std::pair<int, int>> new_pairs = {};
//        for (int k : positions) {
//            if (!linklist.contains(k))
//                continue;
//            Node *n1 = linklist.node_by_key(k);
//            Node *n2 = n1->next;
//            if (!n2 || n1->value != target_pair.first ||
//                n2->value != target_pair.second)
//                continue;
//            Node *left = n1->before;
//            Node *right = n2->next;
//
//            if (left && left->value != BOUNDARY) {
//                remove_position({left->value, n1->value}, left->key);
//                pair_freq_map[{left->value, new_id}].insert(left->key);
//                new_pairs.insert({left->value, new_id});
//            }
//
//            if (right && right->value != BOUNDARY) {
//                remove_position({n2->value, right->value}, n2->key);
//                pair_freq_map[{new_id, right->value}].insert(n1->key);
//                new_pairs.insert({new_id, right->value});
//            }
//
//            n1->value = new_id;
//            linklist.pop(n2->key);
//        }
//        // 把新一轮产生的新 pair 更新到频率队列中
//        for(auto& p : new_pairs) {
//            // 确保这个新产生的 pair 没有被后面的合并处理掉
//            // 仍然存在于map中
//            // 且确保频率小于等于1的不进入频率表 也就是说不考虑合并
//            auto it = pair_freq_map.find(p);
//            if (it != pair_freq_map.end() && it->second.size() > 1)
//                queue.push({it->second.size(), p});
//        }
//    }
//};
