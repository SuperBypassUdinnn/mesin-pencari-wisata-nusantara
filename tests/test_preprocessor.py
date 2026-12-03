from backend.app.engine.preprocessor import preprocess_text, inspect_preprocessing


def test_preprocess_cleaning_and_stemming():
    raw_text = "<p>Harga tiket masuk Rp 15.000,- per orang! Pemandangan indah di pantai kuta bali. Buka 08.00-17.00 WIB. Baca juga artikel menarik lainnya.</p>"
    processed = preprocess_text(raw_text)

    # HTML and prices must be stripped
    assert "<p>" not in processed and "15.000" not in processed
    # Noise words like 'baca', 'artikel' must be filtered by travel stopwords
    assert "baca" not in processed.split()
    assert "artikel" not in processed.split()
    # Tourism domain keywords like 'pantai' must be preserved
    assert "pantai" in processed.split()
    # 'keindahan' / 'pemandangan' should be stemmed to root 'indah' / 'pandang'
    assert "indah" in processed.split() or "pandang" in processed.split()


def test_inspect_preprocessing():
    sample = "Pesona air terjun curug bogor yang sangat memukau."
    result = inspect_preprocessing(sample)
    assert "raw" in result and "tokens" in result and "stemmed" in result
    assert isinstance(result["tokens"], list)


def test_negation_words_survive_stopword_filtering():
    """Regression: Sastrawi drops negations, flipping phrases like 'tidak ramai'."""
    processed = preprocess_text("pantai tidak ramai dengan pemandangan indah")
    assert "tidak" in processed.split()

    processed = preprocess_text("wisata tanpa biaya masuk dan bukan pantai biasa")
    words = processed.split()
    assert "tanpa" in words and "bukan" in words


def test_negation_preserved_in_inspection_steps():
    result = inspect_preprocessing("lokasi belum ramai, jangan datang saat hujan")
    assert "belum" in result["filtered"]
    assert "jangan" in result["filtered"]
    assert "belum" in result["stemmed"]
    assert "jangan" in result["stemmed"]


def test_bukanlah_stems_to_bukan():
    processed = preprocess_text("pemandangan bukanlah yang biasa")
    assert "bukan" in processed.split()


def test_oleh_oleh_term_survives_filtering():
    """Regression: 'oleh' is a Sastrawi stopword but 'oleh-oleh' is core vocabulary."""
    processed = preprocess_text("makanan khas oleh oleh daerah")
    assert "oleh" in processed.split()
    result = inspect_preprocessing("10 oleh-oleh khas jogja")
    assert "oleh" in result["filtered"]


def test_protected_stopwords_across_categories():
    """Protected function words from every category survive filtering."""
    processed = preprocess_text(
        "pantai hanya dibuka jika cuaca cerah, paling dekat dari stasiun "
        "dan tetap gratis untuk semua pengunjung sampai sore"
    )
    words = processed.split()
    for word in (
        "hanya",      # limiter
        "jika",       # conditional
        "paling",     # comparative
        "dekat",      # location
        "dari",       # direction
        "untuk",      # relation
        "semua",      # limiter
        "sampai",     # conditional
    ):
        assert word in words, word

    processed = preprocess_text("jalan menuju puncak lebih menantang di pagi hari")
    words = processed.split()
    # "menuju" stems to "tuju" (Sastrawi); queries stem identically, so the
    # document and query forms still normalize to the same token.
    assert "tuju" in words and "lebih" in words and "di" in words


def test_kept_tokens_covers_whitelist_and_protected():
    from backend.app.engine.preprocessor import (
        KEPT_TOKENS,
        PRESERVED_STOPWORDS,
        WHITELIST,
    )

    assert WHITELIST.issubset(KEPT_TOKENS)
    assert PRESERVED_STOPWORDS.issubset(KEPT_TOKENS)
    assert "tidak" in PRESERVED_STOPWORDS and "di" in PRESERVED_STOPWORDS


def test_destination_names_survive_stemming():
    """Regression: Sastrawi mangles place names (bali -> bal, maluku -> malu)."""
    processed = preprocess_text("wisata bali dan pantai di maluku serta gunung semeru")
    words = processed.split()
    for word in ("bali", "maluku", "semeru", "pantai", "wisata", "gunung"):
        assert word in words, word


def test_more_place_names_survive_stemming():
    processed = preprocess_text("pulau derawan di kalimantan dan pantai mentawai")
    words = processed.split()
    assert "derawan" in words and "mentawai" in words and "pulau" in words


def test_bare_number_tokens_are_removed():
    processed = preprocess_text("dibuka sejak 2016 dengan 100 spot dan 3142 mdpl")
    assert not any(token.isdigit() for token in processed.split())
    assert "spot" in processed.split() and "mdpl" in processed.split()
