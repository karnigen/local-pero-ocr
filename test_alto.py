import unittest

from alto import convert_alto_xml


class ConvertAltoXmlTests(unittest.TestCase):
    def test_converts_page_blocks_lines_words_and_confidence(self) -> None:
        alto = b"""\
        <alto xmlns="http://www.loc.gov/standards/alto/ns-v4#">
          <Layout>
            <Page WIDTH="200" HEIGHT="100">
              <PrintSpace>
                <TextBlock HPOS="10" VPOS="20" WIDTH="80" HEIGHT="30">
                  <TextLine HPOS="10" VPOS="20" WIDTH="80" HEIGHT="20" BASELINE="10 38">
                    <String CONTENT="hello" HPOS="12" VPOS="22" WIDTH="30" HEIGHT="10" WC="0.9"/>
                    <SP WIDTH="4"/>
                    <String CONTENT="world" HPOS="48" VPOS="22" WIDTH="35" HEIGHT="10"/>
                  </TextLine>
                </TextBlock>
              </PrintSpace>
            </Page>
          </Layout>
        </alto>
        """

        result = convert_alto_xml(alto, 200, 100)

        page = result["pages"][0]
        self.assertEqual(page["dimensions"], [100, 200])
        block = page["blocks"][0]
        self.assertEqual(block["geometry"], [[0.05, 0.2], [0.45, 0.5]])
        line = block["lines"][0]
        self.assertEqual(line["geometry"], [[0.05, 0.2], [0.45, 0.4]])
        self.assertEqual(line["words"][0]["value"], "hello")
        self.assertEqual(line["words"][0]["confidence"], 0.9)
        self.assertNotIn("confidence", line["words"][1])

    def test_clips_boxes_to_image_and_falls_back_to_child_bounds(self) -> None:
        alto = b"""\
        <alto>
          <Layout>
            <Page WIDTH="100" HEIGHT="50">
              <PrintSpace>
                <TextBlock HPOS="-10" VPOS="5" WIDTH="40" HEIGHT="20">
                  <TextLine HPOS="-5" VPOS="8" WIDTH="20" HEIGHT="10">
                    <String CONTENT="edge" HPOS="-2" VPOS="10" WIDTH="12" HEIGHT="6"/>
                  </TextLine>
                </TextBlock>
              </PrintSpace>
            </Page>
          </Layout>
        </alto>
        """

        result = convert_alto_xml(alto, 100, 50)

        block = result["pages"][0]["blocks"][0]
        self.assertEqual(block["geometry"], [[0.0, 0.1], [0.3, 0.5]])
        self.assertEqual(block["lines"][0]["geometry"], [[0.0, 0.16], [0.15, 0.36]])
        self.assertEqual(block["lines"][0]["words"][0]["geometry"], [[0.0, 0.2], [0.1, 0.32]])

    def test_rejects_mismatched_page_dimensions(self) -> None:
        alto = b'<alto><Layout><Page WIDTH="100" HEIGHT="50"/></Layout></alto>'

        with self.assertRaisesRegex(ValueError, "do not match"):
            convert_alto_xml(alto, 200, 50)


if __name__ == "__main__":
    unittest.main()
