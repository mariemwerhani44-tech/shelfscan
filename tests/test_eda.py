from src.data.eda import load_boxes, plot, summarize


def test_eda_counts_and_plots(make_dataset, tmp_path):
    data_yaml, _ = make_dataset(n_train=3, n_val=2, n_test=2)
    df = load_boxes(str(data_yaml))
    s = summarize(df)
    assert s.loc["train", "images"] == 3 and s.loc["val", "boxes"] == 2
    files = plot(df, str(tmp_path / "eda"))
    assert len(files) == 3
