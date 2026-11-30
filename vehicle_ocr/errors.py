class ServiceError(Exception):
    def __init__(self, code, status):
        super().__init__(code)
        self.code = code
        self.status = status
