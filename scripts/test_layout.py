"""Offline unit tests for layout.check_map and layout.check_table."""

import unittest
import xml.etree.ElementTree as ET

from layout import check_map, check_table


def table_from(markup):
    return ET.fromstring(markup)


class CheckMapTests(unittest.TestCase):
    def test_valid_variants(self):
        cases = [
            {"lat": "0", "long": "0"},
            {"lat": "90", "long": "180", "zoom": "24"},
            {"lat": "-90", "long": "-180", "zoom": "0"},
            {"lat": "+45.25", "long": "-122.4194", "zoom": "12"},
            {"lat": "-0.0", "long": "+000.5"},
            {"lat": ".5", "long": "-.5", "zoom": "05"},
            {"lat": "1.000000000000000000000000000000", "long": "179.999999"},
            {"lat": "0", "long": "0", "zoom": "00000000000000000000000000000005"},
        ]
        for attrs in cases:
            with self.subTest(attrs=attrs):
                self.assertIsNone(check_map(attrs))

    def test_valid_does_not_mutate(self):
        attrs = {"lat": "35.7", "long": "51.4", "zoom": "10"}
        snapshot = dict(attrs)
        check_map(attrs)
        self.assertEqual(attrs, snapshot)
        self.assertEqual(list(attrs), ["lat", "long", "zoom"])

    def test_missing_required_fields(self):
        for attrs, missing in [({}, "lat"), ({"lat": "1"}, "long"), ({"long": "2"}, "lat")]:
            with self.subTest(attrs=attrs):
                with self.assertRaises(ValueError) as ctx:
                    check_map(attrs)
                self.assertIn(missing, str(ctx.exception))

    def test_unknown_fields_rejected(self):
        with self.assertRaises(ValueError) as ctx:
            check_map({"lat": "1", "long": "2", "style": "x"})
        self.assertIn("style", str(ctx.exception))
        with self.assertRaises(ValueError):
            check_map({"lat": "1", "long": "2", "Zoom": "3"})

    def test_out_of_range(self):
        bad = [
            {"lat": "90.0001", "long": "0"},
            {"lat": "-90.1", "long": "0"},
            {"lat": "0", "long": "180.0000000000000000001"},
            {"lat": "0", "long": "-180.5"},
            {"lat": "90.0000000000000000000000000000001", "long": "0"},
            {"lat": "0", "long": "1" * 5000},
        ]
        for attrs in bad:
            with self.subTest(attrs=str(attrs)[:60]):
                with self.assertRaises(ValueError):
                    check_map(attrs)

    def test_exact_boundary_precision(self):
        check_map({"lat": "90.0000000000000000000000000000", "long": "-180.0000000000000000000000000"})

    def test_non_finite_underscores_and_non_decimal(self):
        bad = [
            "nan", "NaN", "inf", "-inf", "+Infinity", "1_0", "1e1", "1E2", "0x10",
            "12,5", "", " 12", "12 ", "12\n", "１２", "5.", "abc", "--1", "1.2.3", "1" * 5000,
        ]
        for raw in bad:
            for field in ("lat", "long"):
                attrs = {"lat": "1", "long": "1"}
                attrs[field] = raw
                with self.subTest(field=field, raw=raw[:20]):
                    with self.assertRaises(ValueError):
                        check_map(attrs)

    def test_zoom_validation(self):
        for raw in ["0", "24", "+5", "05", "007", "-0"]:
            with self.subTest(raw=raw):
                check_map({"lat": "1", "long": "2", "zoom": raw})
        for raw in ["25", "-1", "1.5", "1e1", "abc", "", " 5", "5 ", "5_0", "+", "٢", "9" * 50, "0" * 30 + "25"]:
            with self.subTest(raw=raw[:20]):
                with self.assertRaises(ValueError) as ctx:
                    check_map({"lat": "1", "long": "2", "zoom": raw})
                self.assertIn("zoom", str(ctx.exception))

    def test_non_string_and_non_dict(self):
        for attrs in [{"lat": 12, "long": "1"}, {"lat": "1", "long": 2.5}, {"lat": "1", "long": "2", "zoom": 12}]:
            with self.subTest(attrs=attrs):
                with self.assertRaises(ValueError):
                    check_map(attrs)
        for attrs in [None, [], "lat=1&long=2"]:
            with self.subTest(attrs=attrs):
                with self.assertRaises(ValueError):
                    check_map(attrs)


class CheckTableTests(unittest.TestCase):
    def test_simple_and_ragged_tables(self):
        check_table(table_from("<table><tr><td>a</td><td>b</td></tr></table>"))
        check_table(table_from("<table><tr><th>h</th></tr><tr><td>d</td></tr></table>"))
        check_table(table_from(
            "<table><caption>Title</caption><tr><td>1</td><td>2</td><td>3</td></tr>"
            "<tr><td>4</td></tr><tr><td>5</td><td>6</td></tr></table>"
        ))

    def test_complex_valid_table(self):
        markup = """
        <table>
          <caption>Quarterly report</caption>
          <tr>
            <th rowspan="2" align="center" valign="middle">Region</th>
            <th colspan="2" align="center">Sales</th>
            <th rowspan="2" valign="bottom">Notes</th>
          </tr>
          <tr>
            <th align="right">Q1</th>
            <th align="right">Q2</th>
          </tr>
          <tr>
            <td>North</td>
            <td colspan="2" align="center">42</td>
            <td rowspan="2" valign="top">ok</td>
          </tr>
          <tr>
            <td>South</td>
            <td>7</td>
            <td>9</td>
          </tr>
        </table>
        """
        check_table(table_from(markup))

    def test_valid_colspan_after_skipping_carried_cell(self):
        check_table(table_from(
            "<table><tr><td rowspan='2'>a</td><td>b</td></tr>"
            "<tr><td colspan='2'>c</td></tr></table>"
        ))

    def test_explicit_and_zero_padded_spans(self):
        check_table(table_from(
            "<table><tr><td rowspan='1' colspan='1'>a</td><td rowspan='02' colspan='003'>b</td></tr>"
            "<tr><td>c</td><td>d</td><td>e</td></tr></table>"
        ))

    def test_valid_uses_20_columns_with_carried_span(self):
        first = "<tr><td rowspan='2'>a</td>" + "<td>x</td>" * 19 + "</tr>"
        second = "<tr>" + "<td>y</td>" * 19 + "</tr>"
        check_table(table_from("<table>" + first + second + "</table>"))

    def test_valid_full_width_without_carried_span(self):
        check_table(table_from("<table><tr>" + "<td>x</td>" * 20 + "</tr></table>"))
        check_table(table_from("<table><tr><td colspan='20'>wide</td></tr></table>"))

    def test_no_mutation(self):
        table = table_from(
            "<table><tr><td rowspan='2' align='left' valign='top'>a</td><td>b</td></tr>"
            "<tr><td>c</td></tr></table>"
        )
        before = ET.tostring(table, encoding="unicode")
        attributes = [(element.tag, dict(element.attrib)) for element in table.iter()]
        check_table(table)
        self.assertEqual(ET.tostring(table, encoding="unicode"), before)
        self.assertEqual([(element.tag, dict(element.attrib)) for element in table.iter()], attributes)

    def test_unknown_attributes_are_ignored(self):
        check_table(table_from(
            "<table class='grid'><tr><td data-x='1' style='color:red'>a</td></tr></table>"
        ))

    def test_width_limit(self):
        with self.assertRaises(ValueError):
            check_table(table_from("<table><tr>" + "<td>x</td>" * 21 + "</tr></table>"))
        with self.assertRaises(ValueError):
            check_table(table_from("<table><tr><td colspan='21'>x</td></tr></table>"))
        with self.assertRaises(ValueError):
            check_table(table_from("<table><tr>" + "<td>x</td>" * 19 + "<td colspan='2'>y</td></tr></table>"))

    def test_carried_span_overflow(self):
        # Row 1 fills all 20 columns and its first cell carries into row 2.
        first = "<tr><td rowspan='2'>carry</td>" + "<td>x</td>" * 19 + "</tr>"
        # Row 2 has 19 free columns; its 20th cell would land in column 21.
        second = "<tr>" + "<td>y</td>" * 20 + "</tr>"
        with self.assertRaises(ValueError) as ctx:
            check_table(table_from("<table>" + first + second + "</table>"))
        self.assertIn("20", str(ctx.exception))
        # A colspan that runs across the carried column also overflows.
        with self.assertRaises(ValueError):
            check_table(table_from(
                "<table>" + first + "<tr><td colspan='20'>y</td></tr></table>"
            ))
        # Two carried columns leave only 18 free columns in row 2.
        first = "<tr><td rowspan='2'>a</td><td rowspan='2'>b</td>" + "<td>x</td>" * 18 + "</tr>"
        second = "<tr>" + "<td>y</td>" * 19 + "</tr>"
        with self.assertRaises(ValueError):
            check_table(table_from("<table>" + first + second + "</table>"))
        # The same carried span is fine while row 2 stays inside 20 columns.
        first = "<tr>" + "<td>x</td>" * 19 + "<td rowspan='2'>carry</td></tr>"
        check_table(table_from("<table>" + first + "<tr><td>y</td><td>z</td></tr></table>"))

    def test_overlap_with_carried_span(self):
        with self.assertRaises(ValueError) as ctx:
            check_table(table_from(
                "<table><tr><td>a</td><td rowspan='2'>b</td></tr>"
                "<tr><td colspan='2'>c</td></tr></table>"
            ))
        self.assertIn("overlap", str(ctx.exception))
        with self.assertRaises(ValueError):
            check_table(table_from(
                "<table><tr><td rowspan='2'>a</td><td>b</td><td rowspan='2'>c</td></tr>"
                "<tr><td colspan='2'>d</td></tr></table>"
            ))

    def test_rowspan_out_of_bounds(self):
        with self.assertRaises(ValueError) as ctx:
            check_table(table_from("<table><tr><td>a</td></tr><tr><td rowspan='2'>b</td></tr></table>"))
        self.assertIn("rowspan", str(ctx.exception))
        with self.assertRaises(ValueError):
            check_table(table_from("<table><tr><td rowspan='3'>a</td></tr><tr><td>b</td></tr></table>"))
        check_table(table_from(
            "<table><tr><td rowspan='3'>a</td><td>b</td></tr><tr><td>c</td></tr><tr><td>d</td></tr></table>"
        ))

    def test_malformed_spans(self):
        bad_values = [
            "0", "00", "-1", "+2", "1.0", "1.5", "abc", "", " 2", "2 ", "2_0",
            "1e1", "٢", "0x2", "1,2", "9" * 5000,
        ]
        for attr in ("rowspan", "colspan"):
            for raw in bad_values:
                markup = f"<table><tr><td {attr}='{raw}'>a</td><td>b</td></tr></table>"
                with self.subTest(attr=attr, raw=raw[:16]):
                    with self.assertRaises(ValueError):
                        check_table(table_from(markup))

    def test_huge_spans_are_bounded(self):
        cases = [
            ("colspan", "9" * 5000),
            ("rowspan", "9" * 5000),
            ("colspan", "999999999"),
            ("rowspan", "1000000000"),
            ("rowspan", "0" * 5000 + "2"),
        ]
        for attr, raw in cases:
            with self.subTest(attr=attr, length=len(raw)):
                with self.assertRaises(ValueError):
                    check_table(table_from(f"<table><tr><td {attr}='{raw}'>a</td></tr></table>"))

    def test_alignment_validation(self):
        for align in ("left", "center", "right"):
            for valign in ("top", "middle", "bottom"):
                check_table(table_from(
                    f"<table><tr><td align='{align}' valign='{valign}'>a</td>"
                    f"<th align='{align}' valign='{valign}'>b</th></tr></table>"
                ))
        check_table(table_from("<table><tr align='center' valign='middle'><td>a</td></tr></table>"))
        for markup in [
            "<table><tr><td align='justify'>a</td></tr></table>",
            "<table><tr><td align='LEFT'>a</td></tr></table>",
            "<table><tr><td align=''>a</td></tr></table>",
            "<table><tr><td valign='baseline'>a</td></tr></table>",
            "<table><tr><td valign='Top'>a</td></tr></table>",
            "<table><tr><th align='middle'>a</th></tr></table>",
            "<table><tr align='right'><td valign='center'>a</td></tr></table>",
            "<table><tr align='justify'><td>a</td></tr></table>",
        ]:
            with self.subTest(markup=markup):
                with self.assertRaises(ValueError):
                    check_table(table_from(markup))

    def test_structure_errors(self):
        bad_markup = [
            "<table></table>",
            "<table><caption>only caption</caption></table>",
            "<table><tr><td>a</td></tr><caption>late</caption></table>",
            "<table><caption>one</caption><caption>two</caption><tr><td>a</td></tr></table>",
            "<table><thead><tr><td>a</td></tr></thead></table>",
            "<table><tr><td>a</td></tr><div>x</div></table>",
            "<table><tr></tr></table>",
            "<table><tr><td>a</td><div>x</div></tr></table>",
            "<table><tr><td>a</td><tr><td>b</td></tr></tr></table>",
            "<table><td>a</td></table>",
            "<div><tr><td>a</td></tr></div>",
        ]
        for markup in bad_markup:
            with self.subTest(markup=markup):
                with self.assertRaises(ValueError):
                    check_table(table_from(markup))

    def test_non_element_inputs(self):
        for value in [None, "table", 42, []]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    check_table(value)


if __name__ == "__main__":
    unittest.main()
