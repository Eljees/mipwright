from mipwright.cli import main


def test_plugins_lists_every_group(capsys):
    assert main(["plugins"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert [line.split(":")[0] for line in out] == [
        "mipwright.models",
        "mipwright.readers",
        "mipwright.grids",
        "mipwright.kinds",
        "mipwright.operations",
    ]
