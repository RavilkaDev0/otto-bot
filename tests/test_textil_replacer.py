from copy import deepcopy
from unittest.mock import AsyncMock

import pytest

from app.schemas.external_schemes.until_schemes import GetProductRequest
from app.services.extermal_service import ExternalService
from app.utils.textil_replacer import (
    replace_stoff_in_text,
    replace_stoff_in_variation,
)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Stoff", "Textil"),
        ("STOFF", "TEXTIL"),
        ("stoff", "textil"),
        ("Stoffe", "Textilien"),
        ("aus Stoffen", "aus Textilien"),
        ("Stoffes", "Textils"),
        ("Polsterstoffs", "Polstertextils"),
        ("Stoffbezug", "Textilbezug"),
        ("stoffbezogen", "textilbezogen"),
        ("STOFFSOFA", "TEXTILSOFA"),
        ("Polsterstoff", "Polstertextil"),
        ("Samtstoffe", "Samttextilien"),
        ("Textilstoff", "Textil"),
        ("textilstoff", "textil"),
        ("Textilpolsterstoff", "Polstertextil"),
        ("Stoff-Bezug", "Textil-Bezug"),
        ("Kunststoff-Stoff-Mix", "Kunststoff-Textil-Mix"),
        ("Textil-Stoff", "Textil"),
        ("Stoff/Textil", "Textil"),
        ("Textil Stoffbezug", "Textilbezug"),
        ("Stoffsofa Textilsofa", "Textilsofa"),
        ("Stofftextil", "Textil"),
        ("Stoffpolsterstoff", "Textilpolstertextil"),
        ("Sitzstoff und Plüschstoff", "Sitztextil und Plüschtextil"),
        ("Stoff, Textil", "Textil, Textil"),
        ("Grau Stoff 3-Sitzer (Stoff)", "Grau Textil 3-Sitzer (Textil)"),
        ("<p>Bezug: <b>Stoff</b></p>", "<p>Bezug: <b>Textil</b></p>"),
    ],
)
def test_replaces_fabric_words(source, expected):
    assert replace_stoff_in_text(source) == expected


@pytest.mark.parametrize(
    "word",
    [
        "Kunststoff",
        "Kunststoff47",
        "Kunststoffbezug",
        "Schaumstofffüllung",
        "Holzwerkstoff",
        "Schadstoffe",
        "Rohstoffen",
        "Lederfaserstoff",
        "Lederpolsterstoff",
        "Kunstlederstoff",
        "Kuntstoff",
        "Textil",
        "Textil Textil",
        "Stoffwechsel",
        "Stofftier",
        "stofflichem",
    ],
)
def test_keeps_other_words(word):
    assert replace_stoff_in_text(word) == word


def _variation():
    return {
        "sku": "Stoff-1",
        "ean": "4071489000000",
        "productDescription": {
            "category": "Stoff",
            "productLine": "Stoffsofa Modern",
            "description": "Sofa aus Stoff und Kunststoff",
            "bulletPoints": ["Bezug: Stoffbezug", "Füße: Kunststoff"],
            "attributes": [
                {"name": "Bezugsstoff", "values": ["Polsterstoff"]},
                {"name": "Material", "values": ["Stoff", "Textil", "Holz", "Holz"]},
            ],
        },
        "mediaAssets": [{"location": "https://example.com/Stoff.jpg"}],
    }


def test_changes_only_values_description_and_bullets():
    variation = _variation()
    replace_stoff_in_variation(variation)

    expected = _variation()
    expected["productDescription"]["description"] = "Sofa aus Textil und Kunststoff"
    expected["productDescription"]["bulletPoints"] = [
        "Bezug: Textilbezug",
        "Füße: Kunststoff",
    ]
    expected["productDescription"]["attributes"] = [
        {"name": "Bezugsstoff", "values": ["Polstertextil"]},
        {"name": "Material", "values": ["Textil", "Holz", "Holz"]},
    ]
    assert variation == expected


@pytest.mark.parametrize(
    "variation",
    [{}, {"productDescription": None}, {"productDescription": {"attributes": None}}],
)
def test_tolerates_missing_fields(variation):
    original = deepcopy(variation)
    replace_stoff_in_variation(variation)
    assert variation == original


@pytest.mark.parametrize("attributes", [5, True, "Stoff", {"Stoff": "Stoff"}])
def test_ignores_unexpected_attribute_types(attributes):
    variation = {"productDescription": {"attributes": attributes}}
    replace_stoff_in_variation(variation)
    assert variation == {"productDescription": {"attributes": attributes}}


async def test_get_products_returns_original_data_if_replacement_fails(monkeypatch):
    def broken(_variation):
        raise RuntimeError("boom")

    monkeypatch.setattr(
        "app.services.extermal_service.replace_stoff_in_variation", broken
    )
    client = AsyncMock()
    client.get_products.return_value = {"productVariations": [_variation()]}

    response = await ExternalService(client).get_products(GetProductRequest(), "jv")

    assert response == {"productVariations": [_variation()]}


@pytest.mark.parametrize("sku", [None, "SKU-1"])
async def test_get_products_returns_textil_without_mutating_client_data(sku):
    source = {"productVariations": [_variation()]}
    client = AsyncMock()
    client.get_products.return_value = source
    client.get_shipping_profile_for_product.return_value = {"shippingProfileId": "p1"}

    response = await ExternalService(client).get_products(
        GetProductRequest(sku=sku), "jv"
    )

    description = response["productVariations"][0]["productDescription"]
    assert description["description"] == "Sofa aus Textil und Kunststoff"
    assert response.get("shipping_profile_id") == ("p1" if sku else None)
    assert source == {"productVariations": [_variation()]}
    client.create_or_update_product.assert_not_called()


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Der Stoff ist weich", "Das Textil ist weich"),
        ("Der hochwertige Polsterstoff", "Das hochwertige Polstertextil"),
        ("der graue, weiche Stoff", "das graue, weiche Textil"),
        ("Hochwertiger Polsterstoff", "Hochwertiges Polstertextil"),
        ("Hochwertiger Polyester-Stoff", "Hochwertiges Polyester-Textil"),
        ("Bequemer Polyester Stoff", "Bequemes Polyester Textil"),
        ("Weicher, robuster Stoff", "Weiches, robustes Textil"),
        ("HOCHWERTIGER STOFF", "HOCHWERTIGES TEXTIL"),
        ("ein weicher Stoff", "ein weiches Textil"),
        ("einen besonders weichen Stoff", "ein besonders weiches Textil"),
        ("für den eleganten Stoff", "für das elegante Textil"),
        ("durch hochwertigen Stoff", "durch hochwertiges Textil"),
        ("Dieser Stoff überzeugt", "Dieses Textil überzeugt"),
        ("Der goldene Stoff", "Das goldene Textil"),
        ("Hochwertiger Stoff/Textil sorgt", "Hochwertiges Textil sorgt"),
        ("Der Stoff-Textil Mix", "Das Textil Mix"),
        ("Anderer Stoff", "Anderes Textil"),
        ("Matter Stoff", "Mattes Textil"),
        ("ein Stoff, der sich gut anfühlt", "ein Textil, das sich gut anfühlt"),
        # dative and genitive are the same for both genders
        ("aus weichem Stoff", "aus weichem Textil"),
        ("mit dem weichen Stoff", "mit dem weichen Textil"),
        ("die Haptik des weichen Stoffes", "die Haptik des weichen Textils"),
        ("aus einem hochwertigen Stoff", "aus einem hochwertigen Textil"),
        # plural
        ("die weichen Stoffe", "die weichen Textilien"),
        # the noun that carries the gender is not "Stoff"
        ("Der Stoffbezug", "Der Textilbezug"),
        ("Der Stoff-Bezug", "Der Textil-Bezug"),
        ("Moderner Stoff Sessel", "Moderner Textil Sessel"),
        ("Hochwertiger Kunststoff", "Hochwertiger Kunststoff"),
        ("Leder oder Stoff", "Leder oder Textil"),
        ("3-Sitzer Stoff", "3-Sitzer Textil"),
    ],
)
def test_grammar_follows_neuter_textil(source, expected):
    assert replace_stoff_in_text(source) == expected
