if __name__ == "__main__":
    if __package__:
        from .. import BPE, Linklist
    else:
        from cpp import BPE, Linklist

    tokens: list[int] = [1, 2, 3, 3, 4, 5, 5, 6, 6, 7, 8, 3, 7, 7, 7, 7, 7, 7, 3, 2, 1, 2, 4, 5, 6, 7, 7, 3, 2, 1, 2, 4, 5, 6, 7, 7, 3, 4, 5, 5, 6, 6, 7, 8, 3, 3]
    # tokens: list[int] = [1, 2, 3, 3, 3, 3, 4, 5]
    ll = Linklist(tokens)

    ll.append(8)
    print(ll)
    print(ll.max())




    bpe = BPE(tokens)

    print(bpe.train(ll.max() + 1, 20))

    # print(ll.size())
