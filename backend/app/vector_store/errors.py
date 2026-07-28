class VectorStoreError(RuntimeError):
    pass


class MilvusClientUnavailable(VectorStoreError):
    pass
