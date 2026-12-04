import random
from itertools import islice

from show_typers.numerals import MAX_NUMBER_DIGITS, insert_numbers, random_number

SAMPLE_SIZE = 3000


def test_insert_numbers_keeps_every_word_in_order():
    words = [f"w{index}" for index in range(SAMPLE_SIZE)]

    result = list(insert_numbers(words, random.Random(1)))

    assert [word for word in result if not word.isdigit()] == words


def test_insert_numbers_inserts_numbers_occasionally():
    result = list(insert_numbers(["w"] * SAMPLE_SIZE, random.Random(1)))

    numbers = len(result) - SAMPLE_SIZE
    assert 0.05 * SAMPLE_SIZE < numbers < 0.25 * SAMPLE_SIZE


def test_insert_numbers_never_inserts_two_numbers_in_a_row():
    result = list(insert_numbers(["w"] * SAMPLE_SIZE, random.Random(2)))

    assert all(not (a.isdigit() and b.isdigit()) for a, b in zip(result, result[1:], strict=False))


def test_random_number_has_one_to_four_digits_without_leading_zero():
    rng = random.Random(3)

    numbers = [random_number(rng) for _ in range(SAMPLE_SIZE)]

    assert {len(number) for number in numbers} == set(range(1, MAX_NUMBER_DIGITS + 1))
    assert all(number.isdigit() for number in numbers)
    assert all(len(number) == 1 or number[0] != "0" for number in numbers)


def test_insert_numbers_works_with_infinite_streams():
    def endless():
        while True:
            yield "w"

    assert len(list(islice(insert_numbers(endless(), random.Random(1)), 10))) == 10
