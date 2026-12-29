"""The rules of Spades, its scores, the computer's play, and the table."""
import random

import pygame
import pytest
from helpers import heard, make_app, run_for

from cardplay import BETWEEN
from cards import Card, cards
from game import (BID, BLIND, NIL, Rules, Spades, allowed, good_bid,
                  score_team)
from main import App
from players import OVER
from tricks import PLAY, winner_of

DECK = [Card(rank, suit) for suit in "SHDC" for rank in range(2, 15)]


# ---- scores --------------------------------------------------------------
@pytest.mark.parametrize("bids, tricks, bags, total, left", (
    ((3, 4), (3, 4), 0, 70, 0), ((3, 4), (5, 4), 0, 72, 2),
    ((3, 4), (2, 4), 5, -70, 5), ((3, 4), (4, 5), 8, 70 + 2 - 100, 0),
    ((3, 4), (4, 6), 9, 70 + 3 - 100, 2),
    ((NIL, 4), (0, 4), 0, 140, 0), ((NIL, 4), (0, 5), 0, 141, 1),
    ((NIL, 4), (1, 4), 0, -100 + 40 + 1, 1),
    ((NIL, 4), (1, 3), 0, -100 - 40 + 1, 1),     # no help for partner
    ((NIL, NIL), (0, 0), 0, 200, 0), ((NIL, NIL), (2, 0), 0, 2, 2),
    ((BLIND, 4), (0, 4), 0, 240, 0), ((4, BLIND), (4, 1), 0, -159, 1)))
def test_scores(bids, tricks, bags, total, left):
    result = score_team(bids, tricks, bags)
    assert (result.total, result.bags) == (total, left)
    assert all(name for name, _ in result.parts)


def test_bags_without_a_penalty():
    assert score_team((3, 4), (4, 5), 8, penalty=False).total == 72


# ---- cards ---------------------------------------------------------------
def test_which_cards_are_allowed():
    hand = cards("5S AH KH")
    assert allowed(hand, [], False) == cards("AH KH")
    assert allowed(hand, [], True) == hand
    assert allowed(cards("5S KS"), [], False) == cards("5S KS")
    assert allowed(hand, [(1, cards("2H")[0])], False) == cards("AH KH")
    assert allowed(hand, [(1, cards("2C")[0])], False) == hand


def test_spades_are_trump():
    trick = [*enumerate(cards("AH 2S KH 3S"))]
    assert winner_of(trick, "S") == 3


def everybody(**how):
    return Spades(humans=(0, 1, 2, 3), seed=4, **how)


def test_the_bids_go_around():
    game = everybody()
    first = (game.dealer + 1) % 4
    for i in range(4):
        assert game.state == BID and game.actor == (first + i) % 4
        assert not game.bid(14) and not game.bid(BLIND)
        assert game.bid(3)
    assert game.state == PLAY and game.due == first
    assert game.team_bid(0) == 6


def test_blind_nil_only_if_behind():
    game = everybody(rules=Rules(blind=True))
    seat = game.actor
    assert not game.may_be_blind(seat)
    game.scores[1 - seat % 2] = 100
    assert game.may_be_blind(seat) and game.bid(BLIND)
    game = everybody()
    game.scores[1 - game.actor % 2] = 400
    assert not game.bid(BLIND)


def play_all(game):
    seen = []
    game.AT_ONCE = True
    for _ in range(4000):
        if game.state in (BETWEEN, OVER):
            break
        game.update(0.03)
        seen += [e[2] for e in game.take_events() if e[0] == "played"]
    assert sorted(seen) == sorted(DECK)
    return game


@pytest.mark.parametrize("level", (0, 1))
def test_a_hand_keeps_to_the_rules(level):
    for seed in range(4):
        game = play_all(Spades(humans=(), seed=seed, level=level, pace=0.01))
        assert sum(game.won) == 13
        broken = False
        for number, trick in enumerate(game.history):
            if trick[0][1].suit == "S" and not broken:
                rest = [c for t in game.history[number:] for s, c in t
                        if s == trick[0][0]]
                assert {c.suit for c in rest} == {"S"}
            broken = broken or any(c.suit == "S" for _, c in trick)


def test_the_computer_bids_well():
    """The bids are near to the tricks that are taken."""
    off = []
    for seed in range(60):
        game = play_all(Spades(humans=(), seed=seed, level=0, pace=0.01))
        off.append(sum(max(0, b) for b in game.bids) - 13)
    assert -4 < sum(off) / len(off) < 1
    assert good_bid(cards("AS KS QS JS AH KH AD KD AC KC 2H 3D 4C")) >= 9
    assert good_bid(cards("2S 3S 2H 3H 5H 2D 4D 6D 8D 2C 3C 5C 7C")) == NIL


def test_the_end_and_a_tie():
    def end(scores):
        game = everybody()
        game.bids, game.won, game.scores = [3] * 4, [3, 3, 3, 3], scores
        game.play_over()
        return game
    assert end([450, 300]).state == OVER
    assert ("game over", 1) in end([450, 460]).events
    game = end([450, 450])
    assert game.state == BETWEEN and ("tie",) in game.events


@pytest.mark.parametrize("level", (1, 2))
def test_the_computer_does_not_look(level):
    found = set()
    for swap in range(3):
        game = Spades(humans=(0, 1, 2, 3), seed=5, level=level)
        for number in (3, 0, 2, 4):
            game.bid(number)
        game.AT_ONCE, game.humans = True, set()
        me = game.due
        others = [s for s in range(4) if s != me]
        hidden = [c for s in others for c in game.hands[s]]
        random.Random(swap).shuffle(hidden)
        for s in others:
            game.hands[s], hidden = hidden[:13], hidden[13:]
        game.dice.seed(4)
        game.choose(me)
        if game.thoughts:
            game.tick()
        found.add(game.trick[0][1])
    assert len(found) == 1


# ---- at the table --------------------------------------------------------
@pytest.fixture
def app(tmp_path):
    app = make_app(tmp_path)
    app.welcoming = False
    return app


@pytest.mark.parametrize("line", [*App.PLAYS])
def test_every_game_starts_asks_and_draws(app, line):
    app.actions()[line]()
    run_for(app, 3, 0.05)
    for key in app.now.questions():
        app.key(key)
        assert len(app.spoken[-1]) > 4
    app.draw()
    app.key(pygame.K_ESCAPE)
    app.key(pygame.K_ESCAPE)
    assert app.page == "game" and app.count_in <= 0


def wait(app):
    for _ in range(3000):
        app.update(0.05)
        if not app.game.moving and not app.pending and (
                app.game.human_turn or app.game.state in (BETWEEN, OVER)):
            return
    pytest.fail("still moving")


def test_a_hand_by_ear_and_no_secrets(app):
    app.start_play("Spades", 6)
    app.game.AT_ONCE = True
    g, known = app.game, set(app.game.hands[0])
    wait(app)
    assert "Your bid" in app.spoken[-1]
    app.key(pygame.K_1)
    app.key(pygame.K_2)
    assert app.now.number == 12
    app.key(pygame.K_4)
    app.key(pygame.K_DOWN)
    assert "3" in app.spoken[-1]
    app.draw()
    app.key(pygame.K_RETURN)
    assert g.bids[0] == 3
    while g.state not in (BETWEEN, OVER):
        wait(app)
        if g.state != PLAY:
            break
        known |= set(g.hands[0]) | g.gone | {c for _, c in g.trick}
        for key in "htyslbr":
            app.key(ord(key))
        told = " ".join(app.spoken)
        assert not [c for c in DECK if c not in known and c.name in told]
        app.now.at = app.now.hand().index(app.now.legal()[0])
        app.key(pygame.K_RETURN)
        app.draw()
    wait(app)
    assert "Press Enter" in app.spoken[-1]
    app.key(pygame.K_RIGHT)
    assert app.spoken[-1].startswith("Trick 1.")
    app.key(pygame.K_RETURN)
    assert g.round == 2


def test_nil_must_be_confirmed(app):
    app.start_play("Spades", 6)
    wait(app)
    app.key(pygame.K_0)
    app.key(pygame.K_RETURN)
    assert app.game.bids[0] is None and "again" in app.spoken[-1]
    app.key(pygame.K_RETURN)
    assert app.game.bids[0] == NIL and heard(app, "bid")


def test_blind_nil_before_the_cards_are_told(app):
    app.set_option("Game type", "extended")
    app.set_option("Blind nil", "on")
    app.start_play("Spades by your rules", 6)
    g = app.game
    g.scores = [0, 200]
    app.now.notes.clear()
    g.new_round()
    app.now.show_events()
    wait(app)
    assert "Spades:" not in app.spoken[-1] and "blind nil" in app.spoken[-1]
    app.key(pygame.K_h)
    assert "not looked" in app.spoken[-1]
    app.draw()
    app.key(pygame.K_n)
    assert g.bids[0] == BLIND


def test_partners_hide_their_cards(app):
    app.start_play("Spades, two players", 4)
    app.game.AT_ONCE = True
    g = app.game
    for _ in range(2):
        wait(app)
        if app.now.covered:
            app.key(pygame.K_h)
            assert "hidden" in app.spoken[-1]
            app.draw()
            app.key(pygame.K_RETURN)
        assert app.now.seat == g.actor
        app.key(pygame.K_RETURN)
    assert g.bids[0] == g.bids[2] == 3


def test_nil_practice(app):
    app.start_play("Practice nil", 4)
    app.game.AT_ONCE = True
    wait(app)
    assert app.game.bids[0] == NIL and app.game.state == PLAY
    app.key(pygame.K_a)
    assert "I would play" in app.spoken[-1]
