import os
from pathlib import Path
import shlex
import subprocess
from tempfile import TemporaryDirectory
import unittest


SOURCE = Path(__file__).resolve().parents[1] / "src/yhwh_shaddai/runtime/lib/shdi"
ROOT = SOURCE.parents[1]


class ConfigurationTests(unittest.TestCase):
    def test_canonical_rc_is_sourceable_and_has_scoped_settings(self):
        with TemporaryDirectory(prefix="yhwh-canonical-rc.") as directory:
            home = Path(directory) / "home"
            work = Path(directory) / "work"
            work.mkdir()
            destination = home / ".global/etc/rc"
            destination.parent.mkdir(parents=True)
            destination.write_text(
                "flavor=dark\n"
                "export yhwh_theme=\"$flavor\"\n"
                "key=f8\nyhwh_keys=(\"$key toggle-files\")\n"
                ": <<'YHWH_SCOPED_SETTINGS'\n/\n    sidebar_width=220\n"
                "$HOME/../work\n    sidebar_width=340\nYHWH_SCOPED_SETTINGS\n",
                encoding="utf-8",
            )
            (home / ".rc").symlink_to(destination)
            env = {name: value for name, value in os.environ.items() if not name.startswith("yhwh_")}
            env.update(HOME=str(home), YHWH_SYSTEM_CONFIG=str(home / "system"),
                       YHWH_CONFIG_HOME=str(home / "config"), YHWH_USER_PREFIX=str(home / ".global"),
                       YHWH_NO_SHELL_RC="0", YHWH_CONFIG_ONLY="1", YHWH_RUNTIME_ROOT=str(ROOT))
            command = ('source "$1"; printf "%s\\n" "$yhwh_theme" "$yhwh_sidebar_width" '
                       '"${yhwh_keys[0]}" "$PWD"')
            script = ROOT / "etc/shell/workspace-rc"
            completed = subprocess.run(["bash", "--noprofile", "--norc", "-c", command, "rc", script],
                                       cwd=work, env=env, text=True, capture_output=True,
                                       check=True, timeout=8)
            self.assertEqual(completed.stdout.splitlines(), ["dark", "340", "f8 toggle-files", str(work)])

    def test_shell_computes_shared_settings_and_bindings(self):
        with TemporaryDirectory(prefix="yhwh-config.") as directory:
            base = Path(directory)
            home = base / "home"
            work = base / "workspace with space"
            system, user, prefix = (base / name for name in ("system", "user", "prefix"))
            for folder in (home, work):
                folder.mkdir()

            def write(path, contents):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(contents, encoding="utf-8")

            write(home / ".bashrc", 'printf "unrelated startup output\\n"\nexport WORKSPACE_CHOICE=light\n')
            write(home / ".bshrc", 'yhwh_theme="$WORKSPACE_CHOICE"\n'
                  'key=f8\nyhwh_keys=("$key toggle-files files" "$key toggle-terminal editor")\n'
                  '# yhwh-key f9 quit\n')
            write(system / "etc/profile", 'yhwh_mouse_sensitivity=$((70 * 2))\n')
            for layer, key, action in ((system, "f7", "help"), (user, "f6", "toggle-files"),
                                       (prefix, "f11", "toggle-terminal"), (work / ".yhwh", "f2", "palette")):
                write(layer / f"etc/keys/{key}.js", f"// command: {action}\nexport default api => api.run('{action}');\n")
            write(user / "etc/settings.d/rc", 'show_hidden=true\n')
            scope = user / "etc/settings.d"
            for part in work.resolve().parts[1:]:
                scope /= "@" + part
            write(scope / "rc", 'show_hidden=false\n')
            write(prefix / "etc/profile", 'if [[ $YHWH_PREFIX == */prefix ]]; then yhwh_sidebar_width=240; fi\n')
            write(work / ".yhwh/etc/profile", 'yhwh_terminal_height=$((12 * 24))\n')
            unsafe = work / ".yhwh/etc/settings.d/rc"
            write(unsafe, 'yhwh_theme=unsafe\ntouch RC_WAS_INSECURE\n')
            unsafe.chmod(0o666)
            write(work / "shared rc", 'yhwh_recordings_directory="$HOME/session videos"\n')
            write(base / "bash-env", f'touch "{base / "BASH_ENV_RAN"}"\n')

            probe = base / "probe.c"
            write(probe, r'''
#include "config.h"
#include <stdio.h>
int main(int argc, char **argv)
{
    struct ShdiConfig config = {0};
    if (argc != 3 || !shdi_config_load(&config, argv[1], argv[2])) return 1;
    printf("%s %d %d %d %d\n", shdi_config_value(&config, "theme"),
           shdi_config_integer(&config, "mouse_sensitivity", 0, 50, 400),
           shdi_config_integer(&config, "sidebar_width", 0, 1, 1000),
           shdi_config_integer(&config, "terminal_height", 0, 1, 1000),
           shdi_config_bool(&config, "show_hidden", true));
    printf("%s %s %s\n", shdi_binding(&config, "f8", "files"),
           shdi_binding(&config, "f8", "editor"), shdi_binding(&config, "f9", "files"));
    puts(shdi_config_value(&config, "recordings_directory"));
    const char *keys[] = {"ctrl/o", "f7", "f6", "f11", "f2"};
    for (size_t i = 0; i < sizeof keys / sizeof keys[0]; ++i) {
        const char *action = shdi_binding(&config, keys[i], "files");
        puts(action ? action : "-");
    }
    shdi_config_free(&config);
    return 0;
}
''')
            driver = base / "probe"
            subprocess.run([*shlex.split(os.environ.get("CC") or "cc"), "-std=c17", "-I", SOURCE,
                            SOURCE / "config.c", probe, "-o", driver], check=True)
            environment = {key: value for key, value in os.environ.items() if not key.startswith("yhwh_")}
            environment.pop("YHWH_NO_SHELL_RC", None)
            environment.update(HOME=str(home), YHWH_SYSTEM_CONFIG=str(system), YHWH_CONFIG_HOME=str(user),
                               YHWH_USER_PREFIX=str(prefix), YHWH_RC="shared rc", BASH_ENV=str(base / "bash-env"))
            result = subprocess.run([driver, ROOT, work], cwd=base, env=environment,
                                    capture_output=True, check=True, text=True, timeout=8)
            shared = ["light 140 240 288 0", "toggle-files toggle-terminal quit", str(home / "session videos")]
            self.assertEqual(result.stdout.splitlines(), [*shared, "open-file", "-", "focus-next", "-", "files-rename"])
            with (work / "shared rc").open("a", encoding="utf-8") as rc:
                rc.write('yhwh_keys_directory="etc/${LEGACY_KEY_FOLDER:-keys}"\n')
            result = subprocess.run([driver, ROOT, work], cwd=base, env=environment,
                                    capture_output=True, check=True, text=True, timeout=8)
            self.assertEqual(result.stdout.splitlines(), [*shared, "open-file", "help", "toggle-files",
                                                         "toggle-terminal", "palette"])

            global_prefix = home / ".global"
            write(global_prefix / "etc/profile", 'yhwh_mouse_sensitivity=180\n')
            write(global_prefix / "etc/keys/f11.js", (prefix / "etc/keys/f11.js").read_text())
            write(global_prefix / "etc/rc", f"# yhwh-origin: {base}\n{work.name}\n"
                  "    theme=dark\n    sidebar_width=345\n/\n    theme=light\n    sidebar_width=250\n")
            (home / ".rc").symlink_to(global_prefix / "etc/rc")
            environment.pop("YHWH_USER_PREFIX")
            result = subprocess.run([driver, ROOT, work], cwd=base, env=environment,
                                    capture_output=True, check=True, text=True, timeout=8)
            self.assertEqual(result.stdout.splitlines(), ["dark 180 345 288 0", *shared[1:], "open-file", "help",
                                                         "toggle-files", "toggle-terminal", "palette"])
            self.assertFalse((base / "BASH_ENV_RAN").exists())
            self.assertFalse((work / "RC_WAS_INSECURE").exists())
