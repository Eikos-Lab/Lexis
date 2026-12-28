import json

import cpp
#
# tokens: list[int] = [0, 1, 2, 2, 3, 4, 5, 6, 7, 7, 8, 9, 2, 2, 3, 4, 5, 6, 7, 6, 5, 4, 3, 6, 9]
# tokens: list[int] = [1, 1, 1, 2, 2, 2, 4, 4, 5, 5, 1, 1, 2, 2, 2, 5, 5, 0]
tokens = [1, 1, 1, 1, 1, 1, 0]


bpe = cpp.BPE(tokens, 2)
#
# print(bpe.get_tokens())
# print(bpe.get_widths())
# for e in bpe.get_pair_freq():
#     print(e.a, e.b, e.frequency, e.start)
# print(bpe.get_positions())
#
# bpe.train(3)
# print(bpe.get_tokens())
# print(bpe.get_widths())
# for e in bpe.get_pair_freq():
#     print(e.a, e.b, e.frequency, e.start)
# print(bpe.get_positions())
# [0, 1, 10, 2, 11, 3, 4, 12, 13, 5, 14, 6, 7, 16, 9, 8, 15]
# [0, 1, 10, 2, 11, 3, 4, 12, -1, 5, 14, 6, 7, 16, 9, 8, 15]






# 1. 0 - n - 1
#    1 - n - 2
#    2 - n - 3
#    . - .
#    i - n - (i + 1)

#  2. 0 - 1
#     1 - 1
#     . _ .
#     i - 1

#  3. 0 - 0
#     1 - 1
#     2 - 3
#     3 - 5
#     . - .
#     i - i == 0 ? 0 : 2 * i - 1

#  4. 0 - 0
#     1 - 1
#     2 - 1
#     . - .
#     i - i == 0 ? 0 : 1

#  5. 0 - 1
#     1 - 1
#     2 - 1
#     . - .
#     i - i == n ? 0 : 1
#
# n = 5
# for i in range(n):
#     a = n - (i + 1)
#     b = 1
#     c = 0 if i == 0 else 2 * i - 1
#     d = 0 if i == 0 else 1
#     e = 0 if i == n else 1
#
#     a_s = a * " "
#     b_s = b * "*"
#     # i == 0 : ""
#     # i != 0 || i != n : c * " "
#     # i == n : c * "*"
#     c_s = ""
#     if i == 0:
#         c_s = ""
#     elif i == n - 1:
#         # 5 - 3 * " *" + " "
#         # 6 - 4 * " *" + " "
#         # n - (n - 2) * " *" + " "
#         c_s = (n - 2) * " *" + " "
#     else:
#         c_s = c * " "
#     d_s = d * "*"
#     e_s = e * "\n"
#
#     print(a_s + b_s + c_s + d_s + e_s, end="")
#
#












