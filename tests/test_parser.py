import unittest

from wiki_voice_actor_scraper import (
    build_voice_actor_json,
    build_wikipedia_url,
    parse_appearances,
)


class ParseAppearancesTest(unittest.TestCase):
    def test_parse_standard_appearances_section_by_category(self):
        html = """
        <div id="mw-content-text">
          <div class="mw-parser-output">
            <h2><span class="mw-headline" id="出演">出演</span></h2>
            <h3><span class="mw-headline" id="テレビアニメ">テレビアニメ</span></h3>
            <ul>
              <li>作品A（キャラクターA）</li>
              <li>作品B（キャラクターB）</li>
            </ul>
            <h3><span class="mw-headline" id="ゲーム">ゲーム</span></h3>
            <ul><li>ゲームA（主人公）</li></ul>
            <h2><span class="mw-headline" id="脚注">脚注</span></h2>
            <ul><li>これは含めない</li></ul>
          </div>
        </div>
        """

        self.assertEqual(
            parse_appearances(html),
            {
                "テレビアニメ": ["作品A：キャラクターA", "作品B：キャラクターB"],
                "ゲーム": ["ゲームA：主人公"],
            },
        )


    def test_year_subheadings_keep_previous_category(self):
        html = """
        <div class="mw-parser-output">
          <h2 id="出演">出演</h2>
          <h3 id="テレビアニメ">テレビアニメ</h3>
          <h4 id="2024年">2024年</h4>
          <ul><li>作品C（役C）</li></ul>
          <h4 id="2025年">2025年</h4>
          <ul><li>作品D（役D）</li></ul>
          <h2 id="外部リンク">外部リンク</h2>
        </div>
        """

        self.assertEqual(
            parse_appearances(html),
            {
                "テレビアニメ": ["作品C：役C", "作品D：役D"],
            },
        )


    def test_parse_newer_mw_heading_wrappers_and_clean_references(self):
        html = """
        <div class="mw-parser-output">
          <div class="mw-heading mw-heading2"><h2 id="出演">出演</h2></div>
          <div class="mw-heading mw-heading3"><h3 id="吹き替え">吹き替え</h3></div>
          <ul>
            <li>海外映画A（人物A）<sup class="reference">[1]</sup></li>
          </ul>
          <div class="mw-heading mw-heading2"><h2 id="注釈">注釈</h2></div>
        </div>
        """

        self.assertEqual(
            parse_appearances(html),
            {
                "吹き替え": ["海外映画A：人物A"],
            },
        )

    def test_formats_work_name_and_multiple_roles(self):
        html = """
        <div class="mw-parser-output">
          <h2 id="出演">出演</h2>
          <h3 id="テレビアニメ">テレビアニメ</h3>
          <ul>
            <li>作品E（2008年 - 2010年、役E、役F） - 2シリーズ</li>
          </ul>
          <h2 id="脚注">脚注</h2>
        </div>
        """

        self.assertEqual(
            parse_appearances(html),
            {
                "テレビアニメ": ["作品E：役E、役F"],
            },
        )

    def test_parse_chinese_appearance_heading(self):
        html = """
        <div class="mw-parser-output">
          <h2 id="演出作品">演出作品</h2>
          <h3 id="電視動畫">電視動畫</h3>
          <ul><li>中文作品（角色甲、角色乙）</li></ul>
          <h2 id="參考資料">參考資料</h2>
        </div>
        """

        self.assertEqual(
            parse_appearances(html),
            {
                "電視動畫": ["中文作品：角色甲、角色乙"],
            },
        )

    def test_build_wikipedia_url_selects_language(self):
        self.assertEqual(
            build_wikipedia_url("花澤香菜", lang="zh"),
            "https://zh.wikipedia.org/wiki/%E8%8A%B1%E6%BE%A4%E9%A6%99%E8%8F%9C",
        )

    def test_build_voice_actor_json_splits_roles_and_adds_ids(self):
        results = {
            "テレビアニメ": [
                "作品E：役E、役F",
                "作品G：役G",
            ]
        }

        data = build_voice_actor_json("花澤香菜", "ja", results)

        self.assertEqual(data["voice_actor_name"], "花澤香菜")
        self.assertEqual(data["language"], "ja")
        self.assertTrue(data["voice_actor_id"].startswith("va_"))
        self.assertEqual(
            data["works"],
            [
                {
                    "category": "テレビアニメ",
                    "work_name": "作品E",
                    "work_id": data["works"][0]["work_id"],
                    "role_name": "役E",
                },
                {
                    "category": "テレビアニメ",
                    "work_name": "作品E",
                    "work_id": data["works"][1]["work_id"],
                    "role_name": "役F",
                },
                {
                    "category": "テレビアニメ",
                    "work_name": "作品G",
                    "work_id": data["works"][2]["work_id"],
                    "role_name": "役G",
                },
            ],
        )
        self.assertEqual(data["works"][0]["work_id"], data["works"][1]["work_id"])
        self.assertTrue(data["works"][0]["work_id"].startswith("work_"))


if __name__ == "__main__":
    unittest.main()
