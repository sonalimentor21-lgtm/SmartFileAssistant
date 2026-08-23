import unittest
import tempfile
import json
import shutil
from pathlib import Path

# Import application components
from file_manager.file_info import get_category, get_file_info
from file_manager.duplicate_detector import calculate_sha256, find_duplicates
from assistant.command_parser import parse_command
from assistant.file_search import search_files
from storage.json_manager import load_config, save_config

class TestSmartFileAssistant(unittest.TestCase):
    
    def test_file_categorization(self):
        self.assertEqual(get_category(".jpg"), "Images")
        self.assertEqual(get_category(".png"), "Images")
        self.assertEqual(get_category(".pdf"), "Documents")
        self.assertEqual(get_category(".txt"), "Documents")
        self.assertEqual(get_category(".mp4"), "Videos")
        self.assertEqual(get_category(".mp3"), "Audio")
        self.assertEqual(get_category(".zip"), "Archives")
        self.assertEqual(get_category(".random_extension"), "Others")

    def test_command_parser(self):
        # Open command
        cmd = parse_command("open homework.pdf")
        self.assertEqual(cmd["action"], "open")
        self.assertEqual(cmd["query"], "homework.pdf")

        # Open command with "my"
        cmd = parse_command("open my physics homework")
        self.assertEqual(cmd["action"], "open")
        self.assertEqual(cmd["query"], "physics homework")

        # Find command
        cmd = parse_command("find physics homework")
        self.assertEqual(cmd["action"], "search")
        self.assertEqual(cmd["query"], "physics homework")

        # Search command
        cmd = parse_command("search biology notes")
        self.assertEqual(cmd["action"], "search")
        self.assertEqual(cmd["query"], "biology notes")

        # Show command
        cmd = parse_command("show PDFs")
        self.assertEqual(cmd["action"], "show")
        self.assertEqual(cmd["query"], "PDFs")

        # Organize command
        cmd = parse_command("organize files")
        self.assertEqual(cmd["action"], "organize")

        # Scan command
        cmd = parse_command("scan files")
        self.assertEqual(cmd["action"], "scan")

        # Read command
        cmd = parse_command("read my physics homework")
        self.assertEqual(cmd["action"], "read")
        self.assertEqual(cmd["query"], "physics homework")

        # Create command
        cmd = parse_command("create file homework.txt")
        self.assertEqual(cmd["action"], "create")
        self.assertEqual(cmd["query"], "homework.txt")

    def test_file_search_and_duplicates(self):
        # Create a temporary directory for file operations tests
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            
            # Create files
            file1 = tmp_path / "homework.pdf"
            file2 = tmp_path / "physics_homework.docx"
            file3 = tmp_path / "notes.txt"
            file4 = tmp_path / "homework_copy.pdf" # will be duplicate of file1
            
            # Write contents
            file1.write_text("Homework solutions content")
            file2.write_text("Physics assignment description")
            file3.write_text("Notes taken in class")
            file4.write_text("Homework solutions content") # identical to file1

            # Test Search
            search_results = search_files(tmp_path, "homework")
            filenames = [f["filename"] for f in search_results]
            self.assertIn("homework.pdf", filenames)
            self.assertIn("physics_homework.docx", filenames)
            self.assertIn("homework_copy.pdf", filenames)
            self.assertNotIn("notes.txt", filenames)

            # Test Duplicates
            all_files = [str(file1), str(file2), str(file3), str(file4)]
            duplicates = find_duplicates(all_files)
            
            self.assertEqual(len(duplicates), 1)
            # Find the duplicate list
            dup_list = list(duplicates.values())[0]
            self.assertIn(str(file1), dup_list)
            self.assertIn(str(file4), dup_list)

if __name__ == "__main__":
    unittest.main()
