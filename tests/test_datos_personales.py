"""tools/datos_personales.py keeps the user's personal profile files out of git."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TOOL = REPO / "tools" / "datos_personales.py"
PROFILE = "CLAUDE.md"
CV = "cv/main_example_es.tex"


def run(cwd, *args, check=True):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=check)


@unittest.skipIf(shutil.which("git") is None, "git not installed")
class DatosPersonales(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        run(self.tmp, "git", "init", "-q")
        run(self.tmp, "git", "config", "user.email", "test@example.com")
        run(self.tmp, "git", "config", "user.name", "Test")
        (self.tmp / "tools").mkdir()
        shutil.copy(TOOL, self.tmp / "tools" / "datos_personales.py")
        (self.tmp / "cv").mkdir()
        (self.tmp / PROFILE).write_text("# Profile for [YOUR_NAME]\n", encoding="utf-8")
        (self.tmp / CV).write_text("\\name{Ejemplo}\n", encoding="utf-8")
        (self.tmp / ".gitignore").write_text("personal/\n", encoding="utf-8")
        run(self.tmp, "git", "add", "-A")
        run(self.tmp, "git", "commit", "-qm", "templates")

    def tool(self, *args, check=True):
        return run(self.tmp, sys.executable, "tools/datos_personales.py", *args, check=check)

    def personalize(self):
        (self.tmp / PROFILE).write_text("# Profile for Persona Real\n", encoding="utf-8")
        (self.tmp / CV).write_text("\\name{Persona Real}\n", encoding="utf-8")

    def test_guardar_copies_and_hides_from_git(self):
        self.personalize()
        self.tool("guardar")
        self.assertEqual((self.tmp / "personal" / PROFILE).read_text(encoding="utf-8"), "# Profile for Persona Real\n")
        self.assertTrue((self.tmp / "personal" / CV).is_file())
        status = run(self.tmp, "git", "status", "--porcelain").stdout
        self.assertEqual(status.strip(), "", "personalized files must not show up for git")
        run(self.tmp, "git", "add", "-A")
        self.assertEqual(run(self.tmp, "git", "diff", "--cached", "--name-only").stdout.strip(), "")

    def test_quitar_restores_templates_and_aplicar_brings_data_back(self):
        self.personalize()
        self.tool("guardar")
        self.tool("quitar")
        self.assertIn("[YOUR_NAME]", (self.tmp / PROFILE).read_text(encoding="utf-8"))
        self.tool("aplicar")
        self.assertIn("Persona Real", (self.tmp / PROFILE).read_text(encoding="utf-8"))
        self.assertEqual(run(self.tmp, "git", "status", "--porcelain").stdout.strip(), "")

    def test_aplicar_desde_other_folder_fills_personal(self):
        src = self.tmp / "respaldo"
        (src / "cv").mkdir(parents=True)
        (src / PROFILE).write_text("# Profile for Persona Real\n", encoding="utf-8")
        (src / "frases-privadas.txt").write_text("Persona Real\n", encoding="utf-8")
        self.tool("aplicar", "--desde", str(src))
        self.assertTrue((self.tmp / "personal" / PROFILE).is_file())
        self.assertTrue((self.tmp / "personal" / "frases-privadas.txt").is_file())
        self.assertIn("Persona Real", (self.tmp / PROFILE).read_text(encoding="utf-8"))

    def test_dot_claude_files_are_kept_under_visible_claude_folder(self):
        rel = ".claude/skills/job-application-assistant/01-candidate-profile.md"
        target = self.tmp / rel
        target.parent.mkdir(parents=True)
        target.write_text("template\n", encoding="utf-8")
        run(self.tmp, "git", "add", "-A")
        run(self.tmp, "git", "commit", "-qm", "skill template")
        target.write_text("real\n", encoding="utf-8")
        self.tool("guardar")
        kept = self.tmp / "personal" / "claude" / "skills" / "job-application-assistant" / "01-candidate-profile.md"
        self.assertEqual(kept.read_text(encoding="utf-8"), "real\n")
        self.tool("quitar")
        self.assertEqual(target.read_text(encoding="utf-8"), "template\n")
        self.tool("aplicar")
        self.assertEqual(target.read_text(encoding="utf-8"), "real\n")

    def test_hook_blocks_private_phrase_and_revisar_flags_it(self):
        (self.tmp / "personal").mkdir()
        (self.tmp / "personal" / "frases-privadas.txt").write_text("# comentario\nPersona Real\n", encoding="utf-8")
        self.assertEqual(self.tool("revisar").returncode, 0)
        (self.tmp / "notas.md").write_text("Hola, soy persona real\n", encoding="utf-8")
        run(self.tmp, "git", "add", "notas.md")
        blocked = run(self.tmp, "git", "commit", "-qm", "leak", check=False)
        self.assertNotEqual(blocked.returncode, 0, "the pre-commit hook must block the private phrase")
        self.assertIn("Persona Real", blocked.stderr)
        self.assertEqual(self.tool("revisar", check=False).returncode, 1)

    def test_revisar_flags_personalized_file_visible_to_git(self):
        self.personalize()
        result = self.tool("revisar", check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("guardar", result.stdout)


if __name__ == "__main__":
    unittest.main()
