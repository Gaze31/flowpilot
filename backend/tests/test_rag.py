from app.engine.rag import find_closest, similarity, split_into_chunks


def test_heading_right_under_a_paragraph_starts_a_new_section():
    text = "# Refunds\n\nMoney comes back in 5 days.\n# Prices\n\nA ticket costs 100."

    assert split_into_chunks(text) == [
        "Refunds: Money comes back in 5 days.",
        "Prices: A ticket costs 100.",
    ]


def test_every_piece_of_a_long_section_keeps_its_heading():
    chunks = split_into_chunks("# Refunds\n\n" + "word " * 300)

    assert len(chunks) == 3
    for chunk in chunks:
        assert chunk.startswith("Refunds: ")
        assert len(chunk) <= 600


def test_similarity_is_high_for_the_same_direction_and_zero_for_unrelated():
    assert similarity([1, 0], [2, 0]) == 1.0
    assert similarity([1, 0], [0, 1]) == 0.0


def test_find_closest_puts_the_best_piece_first():
    chunks = ["ID rule", "price rule", "seat rule"]
    vectors = [[0, 1], [1, 0], [1, 1]]

    result = find_closest([1, 0], chunks, vectors, top=2)

    assert [chunk for score, chunk in result] == ["price rule", "seat rule"]
