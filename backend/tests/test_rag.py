from app.engine.rag import split_into_chunks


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
