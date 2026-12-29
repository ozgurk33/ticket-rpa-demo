import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import advisor
import keyword_router
import knowledge_search
import llm_router
import local_model
import project_files


class KeywordRouterTest(unittest.TestCase):
    def test_most_matches_wins(self):
        self.assertEqual(keyword_router.choose_person("Mailimin şifresi kitlendi"), "Ece Yalın")

    def test_suffixes_and_capitals_match(self):
        self.assertEqual(keyword_router.choose_person("ŞİFREMİ UNUTTUM"), "Ece Yalın")

    def test_short_words_match_whole_word_only(self):
        self.assertEqual(keyword_router.choose_person("Başım ağrıyor"), "")

    def test_different_topics_go_to_human(self):
        self.assertEqual(keyword_router.choose_person("Şifre değişince mail programı açılmadı"), "")

    def test_same_topic_picks_one_of_them(self):
        people = [{"name": "A", "keywords": ["mail"]}, {"name": "B", "keywords": ["mail"]}]
        with patch.object(keyword_router, "PEOPLE", people):
            self.assertIn(keyword_router.choose_person("Mail gelmiyor"), ("A", "B"))


class ModelAnswerTest(unittest.TestCase):
    def test_valid_answer(self):
        answer = 'Cevap: {"reason": "şifre sorunu", "person": "Ece Yalın"}'
        self.assertEqual(llm_router.read_answer(answer), ("Ece Yalın", "şifre sorunu"))

    def test_human_answer(self):
        self.assertEqual(llm_router.read_answer('{"reason": "belirsiz", "person": "insan"}')[0], "")

    def test_unknown_person_is_rejected(self):
        self.assertEqual(llm_router.read_answer('{"reason": "x", "person": "Ali Veli"}')[0], "")

    def test_broken_answer_goes_to_human(self):
        for answer in ("", "bilmiyorum", '{"reason": "yar', '{"reason": 1, "person": null}'):
            self.assertEqual(llm_router.read_answer(answer)[0], "")


class LocalModelTest(unittest.TestCase):
    def test_cloud_model_is_refused(self):
        with patch.object(local_model, "call_ollama") as call:
            with self.assertRaises(RuntimeError):
                local_model.ask_model("", "talep", model="gemma4:31b-cloud")
            call.assert_not_called()

    def test_model_address_is_this_computer(self):
        self.assertTrue(local_model.OLLAMA_URL.startswith("http://127.0.0.1:"))


class AdvisorTest(unittest.TestCase):
    def test_finds_the_right_document(self):
        sections = knowledge_search.find_sections("USB belleğim engellendi")
        self.assertEqual(sections[0]["title"], "USB bellek engellendi")

    def test_unrelated_text_finds_nothing(self):
        self.assertEqual(knowledge_search.find_sections("xyzq"), [])

    def test_step_without_valid_source_is_dropped(self):
        sections = [{"file": "a.md", "title": "Başlık"}]
        answer = '{"steps": [{"text": "doğru", "source": 1}, {"text": "uydurma", "source": 7}]}'
        self.assertEqual(advisor.read_steps(answer, sections), ["1. doğru [a.md: Başlık]"])

    def test_empty_answer_says_no_document(self):
        self.assertEqual(advisor.read_steps('{"steps": []}', []), [advisor.NO_DOCUMENT])


class ProjectFilesTest(unittest.TestCase):
    def test_local_file_is_preferred(self):
        with tempfile.TemporaryDirectory() as folder:
            local_folder = Path(folder)
            (local_folder / "people.json").write_text("[]", encoding="utf-8")
            with patch.object(project_files, "LOCAL_FOLDER", local_folder):
                self.assertEqual(project_files.data_path("people.json"), local_folder / "people.json")
                self.assertEqual(project_files.data_path("scenarios.json").parent, project_files.FOLDER)

    def test_formula_is_written_as_text(self):
        self.assertEqual(project_files.safe_cell("=1+1"), "'=1+1")


if __name__ == "__main__":
    unittest.main()
