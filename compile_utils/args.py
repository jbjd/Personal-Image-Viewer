"""Argument definitions and parsing."""

import os
from argparse import ArgumentParser, Namespace
from enum import StrEnum

from personal_compile_tools.file_operations import find_file_on_path

from compile_utils.code_to_skip import data_files_to_exclude, dlls_to_include
from compile_utils.constants import REPORT_FILE
from compile_utils.module_dependencies import modules_to_include


class ConsoleMode(StrEnum):
    """Options for console mode in nuitka."""

    FORCE = "force"
    DISABLE = "disable"


class NuitkaArgs(StrEnum):
    """Nuitka arguments that are used as part of compilation."""

    DEPLOYMENT = "--deployment"
    EXPERIMENTAL = "--experimental"
    STANDALONE = "--standalone"
    LTO = "--lto"
    MINGW64 = "--mingw64"
    ENABLE_PLUGIN = "--enable-plugin"
    NO_FOLLOW_IMPORT = "--nofollow-import-to"
    INCLUDE_DATA_FILES = "--include-data-files"
    NO_INCLUDE_DATA_FILES = "--noinclude-data-files"
    INCLUDE_MODULE = "--include-module"
    WINDOWS_ICON_FROM_ICO = "--windows-icon-from-ico"
    WINDOWS_CONSOLE_MODE = "--windows-console-mode"
    REMOVE_OUTPUT = "--remove-output"
    QUIET = "--quiet"
    VERBOSE = "--verbose"
    REPORT = "--report"
    UPDATE_CHECK = "--update-check"

    def with_value(self, value: str) -> str:
        """Returns the flag in the format {flag}={value}."""
        return f"{self}={value}"


class PivArgs(StrEnum):
    """Arguments to this compilation script."""

    INSTALL_PATH = "--install-path"
    REPORT = "--report"
    STRIP = "--strip"
    DISTRIBUTION = "--distribution"
    QUIET = "--quiet"
    VERBOSE = "--verbose"
    EXTRA_CHECKS = "--extra-checks"
    NO_CACHE = "--no-cache"
    DEBUG = "--debug"
    SKIP_NUITKA = "--skip-nuitka"
    SKIP_UGLIFY = "--skip-uglify"


class PivPluginArgs(StrEnum):
    """Internal arguments for the Nuitka extension plugin."""

    EXTRA_CHECKS = "--extra-checks"
    PIV_ARGS = "--piv-arguments"


class CompileNamespace(Namespace):
    """Namespace for compilation flags."""

    install_path: str
    report: bool
    debug: bool
    strip: bool
    distribution: bool
    skip_nuitka: bool
    skip_uglify: bool
    quiet: bool
    verbose: bool
    extra_checks: bool
    no_cache: bool

    def __str__(self) -> str:
        return ", ".join(f"{k}={v}" for k, v in self.__dict__.items())


class CompileArgumentParser:
    """Argument Parser for compilation flags."""

    __slots__ = ("arg_parser",)

    def __init__(self) -> None:
        self.arg_parser = ArgumentParser(
            description="Compiles Personal Image Viewer to an executable"
        )

        default_install_path: str = (
            "C:/Program Files/Personal Image Viewer/"
            if os.name == "nt"
            else "/usr/local/personal-image-viewer/"
        )

        self.add_argument(
            PivArgs.INSTALL_PATH, "Path to install to.", default_install_path
        )
        self.add_argument(
            PivArgs.REPORT,
            f"Adds {NuitkaArgs.REPORT.with_value(REPORT_FILE)} flag to nuitka.",
        )
        self.add_argument(
            PivArgs.STRIP,
            "Calls strip on all .exe/.dll/.pyd files after compilation. "
            "Requires strip being installed and on PATH.",
        )
        self.add_argument(
            PivArgs.DISTRIBUTION,
            "Includes licenses. Remove CFLAGS -march=native and -mtune=native and "
            "disables optimization of machine general python code into machine "
            "specific code. If on Windows, also includes needed dlls.",
        )
        self.add_argument(
            PivArgs.QUIET, "Adds --quiet flag to nuitka.", is_development=True
        )
        self.add_argument(
            PivArgs.VERBOSE, "Adds --verbose flag to nuitka.", is_development=True
        )
        self.add_argument(
            PivArgs.EXTRA_CHECKS, "Adds extra checks during build.", is_development=True
        )
        self.add_argument(
            PivArgs.NO_CACHE,
            "Removes cached parts of build process.",
            is_development=True,
        )
        self.add_argument(
            PivArgs.DEBUG,
            (
                "Doesn't move compiled code to install path, doesn't check for root, "
                "assumes --report and --extra_checks, adds "
                f"{NuitkaArgs.WINDOWS_CONSOLE_MODE}={ConsoleMode.FORCE} flag to nuitka."
            ),
            is_development=True,
        )
        self.add_argument(
            PivArgs.SKIP_NUITKA,
            (
                "Skips running nuitka so no compilation takes place. "
                "Only creates the tmp folder as it would be before compilation. "
                f"Disables {PivArgs.NO_CACHE} if also passed."
            ),
            is_development=True,
        )
        self.add_argument(
            PivArgs.SKIP_UGLIFY,
            "Skips uglifying of some python tokens.",
            is_development=True,
        )

    def add_argument(
        self,
        name: str,
        help_text: str,
        default: str | bool = False,
        is_development: bool = False,
    ) -> None:
        """Extension of add_argument to simplify repeated patterns.

        :param name: The name of the argument.
        :param: help_text: A description of what the argument does.
        :param default: The default value. Bools use store_true and strings use store.
        :param is_development: Adds to help text that flag is for dev purposes."""

        if is_development:
            help_text += " This option is exposed for development."

        if default:
            help_text += f" Defaults to {default}."

        action: str = "store_true" if isinstance(default, bool) else "store"

        self.arg_parser.add_argument(
            name, help=help_text, action=action, default=default
        )

    def parse_args(
        self,
        working_folder: str,
        files_to_include: list[str],
        modules_to_skip: list[str],
    ) -> tuple[CompileNamespace, list[str]]:
        """Returns CompileNamespace of user args and list of args to pass to nuitka."""
        args: CompileNamespace = self.arg_parser.parse_args(
            namespace=CompileNamespace()
        )

        if args.quiet and args.verbose:
            raise ValueError(f"Can't pass both {PivArgs.QUIET} and {PivArgs.VERBOSE}")

        icon_relative_path: str = (
            "icon/icon.ico" if os.name == "nt" else "icon/icon.png"
        )
        icon_path: str = os.path.join(working_folder, icon_relative_path)

        nuitka_args: list[str] = [
            f"{PivPluginArgs.PIV_ARGS}={args}",
            NuitkaArgs.STANDALONE,
            NuitkaArgs.LTO.with_value("yes"),
            NuitkaArgs.ENABLE_PLUGIN.with_value("tk-inter"),
            self._get_data_file_arg(icon_path, icon_relative_path),
        ]

        # PivPlugin args
        if args.extra_checks:
            nuitka_args.append(PivPluginArgs.EXTRA_CHECKS)

        if args.debug:
            args.report = True
            args.extra_checks = True
        else:
            nuitka_args.append(NuitkaArgs.DEPLOYMENT)
            nuitka_args.append(NuitkaArgs.REMOVE_OUTPUT)
            nuitka_args.append(NuitkaArgs.UPDATE_CHECK.with_value("never"))

        if args.report:
            nuitka_args.append(NuitkaArgs.REPORT.with_value(REPORT_FILE))

        if args.quiet:
            nuitka_args.append(NuitkaArgs.QUIET)
        elif args.verbose:
            nuitka_args.append(NuitkaArgs.VERBOSE)

        nuitka_args += [
            self._get_data_file_arg(os.path.join(working_folder, f), f)
            for f in files_to_include
        ]

        nuitka_args += [
            NuitkaArgs.NO_FOLLOW_IMPORT.with_value(module) for module in modules_to_skip
        ]
        nuitka_args += [
            NuitkaArgs.NO_INCLUDE_DATA_FILES.with_value(glob)
            for glob in data_files_to_exclude
        ]
        if not args.distribution:
            nuitka_args.append(
                NuitkaArgs.NO_INCLUDE_DATA_FILES.with_value("tk/license.terms")
            )

        nuitka_args += [
            NuitkaArgs.INCLUDE_MODULE.with_value(module)
            for module in modules_to_include
        ]

        if os.name == "nt":
            console_node: str = ConsoleMode.FORCE if args.debug else ConsoleMode.DISABLE
            nuitka_args += [
                NuitkaArgs.EXPERIMENTAL.with_value("force-mingw64"),
                NuitkaArgs.MINGW64,
                NuitkaArgs.WINDOWS_ICON_FROM_ICO.with_value(icon_path),
                NuitkaArgs.WINDOWS_CONSOLE_MODE.with_value(console_node),
            ]

            if args.distribution:
                nuitka_args += [
                    self._get_data_file_arg(find_file_on_path(file), file)
                    for file in (dlls_to_include)
                ]

        return args, nuitka_args

    @staticmethod
    def _get_data_file_arg(abs_path: str, rel_path: str) -> str:
        return NuitkaArgs.INCLUDE_DATA_FILES.with_value(f"{abs_path}={rel_path}")
