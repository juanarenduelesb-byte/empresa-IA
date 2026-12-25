"""Errores de las reglas del centro. Llevan un mensaje que se puede enseñar tal cual en recepción."""


class ErrorCentro(Exception):
    """Base: la operación no se ha hecho y no ha dejado nada a medias."""


class DatoNoValido(ErrorCentro):
    pass


class Conflicto(ErrorCentro):
    """Otra persona ha cambiado lo mismo mientras tanto."""


class Cambiado(Conflicto):
    """Lo que se iba a guardar encima ya no es lo que enseñaba la pantalla: hay que volver a leerlo."""


class NoEncontrado(ErrorCentro):
    pass


class Solape(ErrorCentro):
    def __init__(self, mensaje: str, citas: list[int]):
        super().__init__(mensaje)
        self.citas = citas


class FueraDeHorario(ErrorCentro):
    pass


class BonoNoValido(ErrorCentro):
    pass


class CajaCerrada(ErrorCentro):
    pass


class SinStock(ErrorCentro):
    pass
