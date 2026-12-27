"""Error común de los servicios del estudio."""


class StudyError(Exception):
    """Operación rechazada por una regla del estudio. `status` es el código HTTP que corresponde."""

    def __init__(self, mensaje: str, status: int = 409):
        super().__init__(mensaje)
        self.status = status
