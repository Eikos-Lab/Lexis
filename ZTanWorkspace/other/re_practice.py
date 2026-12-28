# import regex as re
#
# pattern = re.compile(r"\s+")  # 由你填写
#
# cases = [
#     ("Hello World", [" "]),
#     ("Hello   World  Python", ["   ", "  "]),
#     ("A\tB\t\tC", ["\t", "\t\t"]),
#     ("哈姆雷特　生存还是毁灭", ["\u3000"]),
#     ("Hello \t\n  World", [" \t\n  "]),
#     ("A\r\nB\n\nC\rD", ["\r\n", "\n\n", "\r"]),
#     ("Hello世界！2026", []),
#     ("  Hello\t世界\n\n", ["  ", "\t", "\n\n"]),
#     ("", []),
# ]
#
# for i, (text, expected) in enumerate(cases, start=1):
#     result = pattern.findall(text)
#
#     assert result == expected, (
#         f"Test {i:02d} failed\n"
#         f"Expected: {expected!r}\n"
#         f"Actual:   {result!r}"
#     )
#
#     # print(f"Test {i:02d} passed")
#
# import regex as re
#
# pattern = re.compile(r"\p{N}{1,3}")  # 由你填写
#
# cases = [
#     ("123", ["123"]),
#     ("1234", ["123", "4"]),
#     ("1234567890", ["123", "456", "789", "0"]),
#     ("2026年12月22日", ["202", "6", "12", "22"]),
#     ("3.1415926", ["3", "141", "592", "6"]),
#     ("-12345.6789", ["123", "45", "678", "9"]),
#     ("Hello123World4567", ["123", "456", "7"]),
#     ("１２３４５６", ["１２３", "４５６"]),
#     ("第Ⅲ幕第Ⅳ场", ["Ⅲ", "Ⅳ"]),
#     ("x² + y³ = 100", ["²", "³", "100"]),
#     ("½杯水", ["½"]),
#     ("一二三四五", []),
#     ("Hello World!", []),
#     ("", []),
# ]
#
# for i, (text, expected) in enumerate(cases, start=1):
#     result = pattern.findall(text)
#
#     assert result == expected, (
#         f"Test {i:02d} failed\n"
#         f"Expected: {expected!r}\n"
#         f"Actual:   {result!r}"
#     )
#
#     # print(f"Test {i:02d} passed")
#
# import regex as re
#
# pattern = re.compile(r"\s*[\n\r]")  # 由你填写
#
# cases = [
#     ("Hello\nWorld", ["\n"]),
#     ("Hello\rWorld", ["\r"]),
#     ("Hello\r\nWorld", ["\r\n"]),
#     ("Hello\n\nWorld", ["\n\n"]),
#     ("Hello   \nWorld", ["   \n"]),
#     ("Hello\t\nWorld", ["\t\n"]),
#     ("Hello\n   World", ["\n"]),
#     ("Hello   \n   World", ["   \n"]),
#     ("A\n \nB", ["\n \n"]),
#     ("A \t\r\n  \n  B", [" \t\r\n  \n"]),
#     ("A\u3000\nB", ["\u3000\n"]),
#     ("A\nB\nC", ["\n", "\n"]),
#     ("Hello World", []),
#     ("Hello\tWorld", []),
#     ("   ", []),
#     ("\n\n\n", ["\n\n\n"]),
#     ("  \n  ", ["  \n"]),
#     ("", []),
# ]
#
# for i, (text, expected) in enumerate(cases, start=1):
#     result = pattern.findall(text)
#
#     assert result == expected, (
#         f"Test {i:02d} failed\n"
#         f"Input:    {text!r}\n"
#         f"Expected: {expected!r}\n"
#         f"Actual:   {result!r}"
#     )
#
#     # print(f"Test {i:02d} passed")
#
# import regex as re
#
# pattern = re.compile(r"\s+(?!\S)")  # 由你填写
#
# cases = [
#     ("Hello World", []),
#     ("Hello  World", [" "]),
#     ("Hello   World", ["  "]),
#     ("Hello    World", ["   "]),
#
#     ("Hello ", [" "]),
#     ("Hello  ", ["  "]),
#     ("Hello   ", ["   "]),
#
#     (" Hello", []),
#     ("  Hello", [" "]),
#     ("   Hello", ["  "]),
#
#     ("A\tB", []),
#     ("A\t\tB", ["\t"]),
#     ("A \t B", [" \t"]),
#     ("A\u3000B", []),
#     ("A\u3000\u3000B", ["\u3000"]),
#
#     ("A\nB", []),
#     ("A\n\nB", ["\n"]),
#     ("A   \nB", ["   "]),
#
#     ("A  B   C    D", [" ", "  ", "   "]),
#     ("  A   B  ", [" ", "  ", "  "]),
#
#     (" ", [" "]),
#     ("   ", ["   "]),
#     ("Hello", []),
#     ("", []),
# ]
#
# for i, (text, expected) in enumerate(cases, start=1):
#     result = pattern.findall(text)
#
#     assert result == expected, (
#         f"Test {i:02d} failed\n"
#         f"Input:    {text!r}\n"
#         f"Expected: {expected!r}\n"
#         f"Actual:   {result!r}"
#     )
#
#     # print(f"Test {i:02d} passed")
#
# # print(f"\nAll {len(cases)} tests passed.")
#
#
# import regex as re
#
# pattern = re.compile(r" ?[^\s\p{L}\p{N}]+[\r\n/]*")  # 由你填写
#
# cases = [
#     ("Hello!", ["!"]),
#     ("Hello !", [" !"]),
#     ("Hello   !", [" !"]),
#     ("Hello\t!", ["!"]),
#     ("你好　！", ["！"]),
#
#     ("你好，世界。", ["，", "。"]),
#     ("什么？！", ["？！"]),
#     ("真的吗？？？", ["？？？"]),
#     ("他说：“你好！”", ["：“", "！”"]),
#
#     ("Hello!\n", ["!\n"]),
#     ("Hello!\r\n", ["!\r\n"]),
#     ("Hello!\n\n", ["!\n\n"]),
#     ("Hello !\nWorld", [" !\n"]),
#     ("你好。\n世界！\n", ["。\n", "！\n"]),
#
#     ("C++", ["++"]),
#     ("x = 123", [" ="]),
#     ("a != b", [" !="]),
#     ("a += b;", [" +=", ";"]),
#     ("std::vector<int>", ["::", "<", ">"]),
#
#     ("我喜欢🎹！", ["🎹！"]),
#     ("Hello 🎵🎶", [" 🎵🎶"]),
#     ("3.1415926", ["."]),
#
#     ("A!\n/B", ["!\n/"]),
#     ("A!\n//B", ["!\n//"]),
#     ("A!\n/\nB", ["!\n/\n"]),
#
#     ("Hello World", []),
#     ("你好世界", []),
#     ("123456", []),
#     ("   ", []),
#     ("\n\n", []),
#     ("", []),
# ]
#
# for i, (text, expected) in enumerate(cases, start=1):
#     result = pattern.findall(text)
#
#     assert result == expected, (
#         f"Test {i:02d} failed\n"
#         f"Input:    {text!r}\n"
#         f"Expected: {expected!r}\n"
#         f"Actual:   {result!r}"
#     )
#
#     # print(f"Test {i:02d} passed")
#
# # print(f"\nAll {len(cases)} tests passed.")
#
#
# import regex as re
#
# pattern = re.compile(
#     r"[^\r\n\p{L}\p{N}]?"  # 已完成
#     r"[\p{Lu}\p{Lt}\p{Lm}\p{Lo}\p{M}]*"               # Unicode 前半部分
#     r"[\p{Ll}\p{Lm}\p{Lo}\p{M}]+"               # Unicode 后半部分
#     r"(?i:'s|'t|'re|'ve|'m|'ll|'d)?"           # 英文缩写
# )
#
# cases = [
#     # 基础英文
#     ("hello", ["hello"]),
#     ("Hello", ["Hello"]),
#     ("Hello World", ["Hello", " World"]),
#     ("Apple Banana Cherry", ["Apple", " Banana", " Cherry"]),
#
#     # 大小写变化
#     ("HELLO", []),
#     ("ABC", []),
#     ("ABCdef", ["ABCdef"]),
#     ("getTokenID", ["get", "Token"]),
#     ("camelCase", ["camel", "Case"]),
#     ("iPhone", ["i", "Phone"]),
#
#     # 中文
#     ("我爱你", ["我爱你"]),
#     ("哈姆雷特", ["哈姆雷特"]),
#     ("你好，世界", ["你好", "，世界"]),
#     ("生存，还是毁灭？", ["生存", "，还是毁灭"]),
#     ("哈姆雷特　你好", ["哈姆雷特", "\u3000你好"]),
#
#     # 中英文混合
#     ("我爱Python", ["我爱Python"]),
#     ("Hello世界", ["Hello世界"]),
#     ("Python语言", ["Python语言"]),
#
#     # 英文缩写
#     ("he's", ["he's"]),
#     ("don't", ["don't"]),
#     ("you're", ["you're"]),
#     ("we've", ["we've"]),
#     ("he'll", ["he'll"]),
#     ("she'd", ["she'd"]),
#     ("he'S", ["he'S"]),
#     ("you'RE", ["you'RE"]),
#
#     # 前缀
#     (" Hello", [" Hello"]),
#     ("   Hello", [" Hello"]),
#     (",Hello", [",Hello"]),
#     ("!hello", ["!hello"]),
#     ("\nHello", ["Hello"]),
#     ("\rHello", ["Hello"]),
#
#     # 数字
#     ("Python3", ["Python"]),
#     ("123Hello456", ["Hello"]),
#     ("2026年", ["年"]),
#
#     # 边界情况
#     ("123456", []),
#     ("!!!", []),
#     ("   ", []),
#     ("", []),
# ]
#
# for i, (text, expected) in enumerate(cases, start=1):
#     result = pattern.findall(text)
#
#     assert result == expected, (
#         f"Test {i:02d} failed\n"
#         f"Input:    {text!r}\n"
#         f"Expected: {expected!r}\n"
#         f"Actual:   {result!r}"
#     )
#
#     print(f"Test {i:02d} passed")
#
# print(f"\nAll {len(cases)} tests passed.")