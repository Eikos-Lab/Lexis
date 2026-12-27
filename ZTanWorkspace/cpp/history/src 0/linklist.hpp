//// ZTan 2026 12 17
//#pragma once
//
//#include "./node.hpp"
//#include <algorithm>
//#include <unordered_map>
//#include <iostream>
//#include <limits>
//#include <stdexcept>
//#include <vector>
//
//class Linklist {
//    std::unordered_map<int, Node> mapping = {};
//    int next_id = 100;
//
//    Node *head = nullptr;
//    Node *tail = nullptr;
//
//    Linklist(const Linklist &) = delete;
//    Linklist &operator=(const Linklist &) = delete;
//
//public:
//
//    Linklist() = default;
//    Linklist(const std::vector<int> &input_list) {
//        extend(input_list);
//    }
//    ~Linklist() = default;
//
//    Node *get_head() { return head; }
//    Node *get_tail() { return tail; }
//
//    std::pair<int, int> operator[](int i) {
//        Node* n = node_by_index(i);
//        return {n->key, n->value};
//    }
//
//    int size() { return mapping.size(); }
//
//    Node *node_by_index(int i) {
//        if(i< 0 || i >= size()) throw std::runtime_error("Linklist: operator[] out of the index!");
//
//        int d_head = i;
//        int d_tail = size() - 1 - i;
//
//        Node *n = nullptr;
//
//        if (d_head < d_tail) {
//            n = head;
//            for (int j = 0; j < d_head; j++)
//                n = n->next;
//        } else {
//            n = tail;
//            for (int j = 0; j < d_tail; j++)
//                n = n->before;
//        }
//
//        return n;
//    }
//
//    [[clang::annotate("pycpp:lookup")]]
//    Node *node_by_key(int key) {
//        auto it = mapping.find(key);
//        return it == mapping.end() ? nullptr : &it->second;
//    }
//
//    bool contains(int key) {
//        return mapping.contains(key);
//    }
//
//    void append(int v) {
//        insert_before(nullptr, v);
//    }
//
//    void insert_by_key(int k, int v) {
//        insert_before(&mapping.at(k), v);
//    }
//
//    void insert_by_index(int i, int v) {
//        insert_before(node_by_index(i), v);
//    }
//
//    void extend(const std::vector<int> &input_list) {
//        mapping.reserve(mapping.size() + input_list.size());
//        for (int x : input_list)
//            append(x);
//    }
//
//    void pop(int key) {
//        auto it = mapping.find(key);
//        if (it == mapping.end())
//            return;
//        Node *left = it->second.before;
//        Node *right = it->second.next;
//        mapping.erase(it);
//
//        if (right) {
//            right->before = left;
//        } else {
//            tail = left;
//        }
//        if (left) {
//            left->next = right;
//        } else {
//            head = right;
//        }
//    }
//
//    void print() {
//        Node* n = head;
//        while (n != nullptr) {
//            std::cout << n->value;
//            if (n->next)
//                std::cout << ", ";
//            n = n->next;
//        }
//        std::cout << "\n";
//    }
//
//    int max() {
//        Node *n = head;
//        int max = n ? n->value : 0;
//        for (; n; n = n->next) {
//            max = std::max(max, n->value);
//        }
//        return max;
//    }
//
//    std::string str() const {
//        std::string s = "[";
//        for (const Node* n = head; n; n = n->next) {
//            s += std::to_string(n->value);
//            if (n->next) s += ", ";
//        }
//        s += ']';
//        return s;
//    }
//
//    void insert_before(Node* right, int value) {
//        if (next_id == std::numeric_limits<int>::max())
//            throw std::overflow_error("No free node IDs");
//        Node *left = right ? right->before : tail;
//        auto [it, inserted] = mapping.try_emplace(next_id, next_id, value);
//        if (!inserted) throw std::logic_error("insert_before: Duplicate node ID");
//        next_id++;
//        Node* n = &it->second;
//        n->before = left;
//        n->next = right;
//        if (right) {
//            right->before = n;
//        } else {
//            tail = n;
//        }
//        if (left) {
//            left->next = n;
//        } else {
//            head = n;
//        }
//    }
//};
