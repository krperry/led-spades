"""Draws LED Spades: a table with cards of light."""
import pygame

from device import CYAN
from panel import BLACK
from tricks import TrickPanel


class Board(TrickPanel):
    CASE, TRIM = (24, 42, 58), (110, 200, 230)


def draw_icon(big: pygame.Surface) -> None:
    pygame.draw.rect(big, (28, 62, 84), (0, 0, 1024, 1024),
                     border_radius=180)
    pygame.draw.rect(big, BLACK, (90, 90, 844, 844), border_radius=80)
    board = Board()
    board.pip(big, "S", (512, 520), 270, CYAN)
