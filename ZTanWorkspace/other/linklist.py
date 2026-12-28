# # 支持顺序查找 key标记
#
# class Node:
#
#     def __init__(
#             self,
#             value: int | None,
#             key: int,
#             before: int | None,
#             next: int | None
#     ):
#         self.value = value
#         self.key = key
#         self.before = before
#         self.next  = next
#
#     def __sub__(self, other: int):
#         key: int = self.key
#         for i in range(int):
#             key = self.before
#
# class LinkList:
#
#     def __init__(self, data: list[int] = None):
#         self.__data: dict[int, Node] = {}
#         self.__max_key: int = 0xA001
#         self.__head_key: int = self.__max_key
#         self.__tail_key: int = self.__head_key
#         self.__data[self.__head_key] = Node(None, self.__head_key, None, None)
#
#         if data is not None:
#             self.extend(data)
#
#     def append(self, value):
#         key_new = self.__max_key + 1 # 新 key 永远从最大id来 确保不重复
#         self.__data[self.__tail_key].next = key_new  # 尾部连接到新key
#         self.__data[key_new] = Node(value, key_new, self.__tail_key, None)
#         self.__tail_key = key_new
#         self.__max_key += 1
#
#     def extend(self, data):
#         for x in data:
#             self.append(x)
#
#     def get(self, key) -> Node:
#         if self.__data.get(key, 0) == 0:
#             raise f"get: I didn't find this key: {key}!"
#         node = self.__data[key]
#         if node.value is None:
#             raise f"get: You can't access to head!"
#         return node
#
#     def head(self) -> Node:
#         return self.__data[self.__data[self.__head_key].next]
#
#     def pop(self, key):
#         node = self.get(key)
#         if node.next is not None:
#             # 非尾巴
#             self.__data[node.before].next = node.next
#             self.__data[node.next].before = self.__data[node.before].key
#         else:
#             # 删尾巴
#             self.__tail_key = self.__data[node.before].key
#             self.__data[node.before].next = None
#         del node
#
#     def values(self) -> list[int]:
#         node: Node = self.head()
#         result: list[int] = []
#         while node.next is not None:
#             result.append(node.value)
#             node = self.__data[node.next]
#         result.append(node.value)
#         return result
#
#     def __str__(self):
#         return str(self.values())
#
#     def __getitem__(self, key):
#         if self.__data.get(key, 0) == 0:
#             raise f"get: I didn't find this key: {key}!"
#         node = self.__data[key]
#         if node.value is None:
#             raise f"get: You can't access to head!"
#         return node.value
#
#
# if __name__ == "__main__":
#     a = []
#
#     for i in range(10):
#         a.append(i)
#
#     l = LinkList(a)
#
#     print(l)
#     l.pop(l.head().key)
#     # l.append(100)
#     # print(l)
#     #
#     # print(l[0])
