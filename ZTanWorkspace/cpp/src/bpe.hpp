// ZTan 2026 12 17
#pragma once

#include "./linklist.hpp"
#include <map>
#include <set>
#include <algorithm>
#include <utility>
#include <vector>

class BPE {
    Linklist linklist = {};
    std::map<std::pair<int, int>, std::set<int>> pair_freq_map = {};
    int next_id = 0;
    // 统一边界 在预处理的时候记录每一个 BOUNDARY 的k v 对 之后可借此恢复
    static constexpr int BOUNDARY = -1;
public:
    BPE(const std::vector<int>& tokens) : linklist(tokens) {
        pair_freq_map = pair_frequency_init();
    }
    std::map<std::pair<int, int>, int> train(int vocab_size,
                                             int target_vocab_size) {
        next_id = vocab_size;
        std::map<std::pair<int, int>, int> merges = {};
        while (vocab_size < target_vocab_size && !pair_freq_map.empty()) {
            auto it =
                std::max_element(pair_freq_map.begin(), pair_freq_map.end(),
                                 [](const auto &a, const auto &b) {
                                     return a.second.size() < b.second.size();
                                 });
            // 同频时 max_element 保留 map 中字典序最小的 pair。
            if (it->second.size() < 2)
                break;
            std::pair<int, int> target_pair = it->first;
            merge(target_pair, next_id);
            merges[target_pair] = next_id;
            next_id++;
            vocab_size++;
        }

        return merges;
    }
private:
     std::map<std::pair<int, int>, std::set<int>> pair_frequency_init() {
         std::map<std::pair<int, int>, std::set<int>> result = {};
         for (Node* n = linklist.get_head(); n && n->next; n = n->next) {
            if (n->value == BOUNDARY || n->next->value == BOUNDARY)
                continue;

            result[{n->value, n->next->value}].insert(n->key);
        }
         return result;
      }

      void remove_position(std::pair<int, int> p, int key) {
          auto it = pair_freq_map.find(p);
          if (it == pair_freq_map.end())
              return;
          it->second.erase(key);
          if (it->second.empty())
            pair_freq_map.erase(it);
      }

      void merge(const std::pair<int, int>& target_pair, int new_id) {
            auto positions = std::move(pair_freq_map.at(target_pair));
            pair_freq_map.erase(target_pair);

            for (int k : positions) {
                if (!linklist.contains(k))
                    continue;

                Node* n1 = linklist.node_by_key(k);
                Node* n2 = n1->next;

                if (!n2 ||
                    n1->value != target_pair.first ||
                    n2->value != target_pair.second)
                    continue;

                Node* left = n1->before;
                Node* right = n2->next;

                if (left && left->value != BOUNDARY) {
                    remove_position({left->value, n1->value}, left->key);
                    pair_freq_map[{left->value, new_id}].insert(left->key);
                }

                if (right && right->value != BOUNDARY) {
                    remove_position({n2->value, right->value}, n2->key);
                    pair_freq_map[{new_id, right->value}].insert(n1->key);
                }

                n1->value = new_id;
                linklist.pop(n2->key);
            }
}
};
