"""Language detection service for repository source code"""
from enum import Enum
from typing import Optional
from dataclasses import dataclass
import structlog

logger = structlog.get_logger(__name__)


class Language(str, Enum):
    """Supported programming languages"""
    NODEJS = "nodejs"
    PYTHON = "python"
    GO = "go"
    RUBY = "ruby"
    JAVA = "java"
    PHP = "php"
    RUST = "rust"
    DOTNET = "dotnet"
    DOCKERFILE = "dockerfile"
    PROCFILE = "procfile"


@dataclass
class LanguageDetectionResult:
    """Result of language detection"""
    language: Language
    buildpack: str  # CNB buildpack URI for the language
    confidence: float  # 0.0-1.0, how confident we are
    detected_files: list[str]  # Files that led to detection


class LanguageDetectionService:
    """Service for detecting programming language from repository files"""

    # Buildpack URIs for Cloud Native Buildpacks
    BUILDPACK_URIS = {
        Language.NODEJS: "heroku/nodejs",
        Language.PYTHON: "heroku/python",
        Language.GO: "heroku/go",
        Language.RUBY: "heroku/ruby",
        Language.JAVA: "heroku/java",
        Language.PHP: "heroku/php",
        Language.RUST: "heroku/rust",
        Language.DOTNET: "heroku/dotnet",
        Language.PROCFILE: "heroku/procfile",
    }

    # File detection patterns in priority order
    DETECTION_PATTERNS = [
        {
            "language": Language.DOCKERFILE,
            "files": ["Dockerfile"],
            "buildpack": None,  # Use Dockerfile as-is, no buildpack needed
            "confidence": 1.0,
        },
        {
            "language": Language.PROCFILE,
            "files": ["Procfile"],
            "buildpack": LanguageDetectionService.BUILDPACK_URIS.get(Language.PROCFILE),
            "confidence": 1.0,
        },
        {
            "language": Language.NODEJS,
            "files": ["package.json"],
            "buildpack": LanguageDetectionService.BUILDPACK_URIS.get(Language.NODEJS),
            "confidence": 1.0,
        },
        {
            "language": Language.PYTHON,
            "files": ["requirements.txt", "setup.py", "Pipfile", "pyproject.toml"],
            "buildpack": LanguageDetectionService.BUILDPACK_URIS.get(Language.PYTHON),
            "confidence": 1.0,
        },
        {
            "language": Language.GO,
            "files": ["go.mod", "go.sum"],
            "buildpack": LanguageDetectionService.BUILDPACK_URIS.get(Language.GO),
            "confidence": 1.0,
        },
        {
            "language": Language.RUBY,
            "files": ["Gemfile", "Gemfile.lock"],
            "buildpack": LanguageDetectionService.BUILDPACK_URIS.get(Language.RUBY),
            "confidence": 1.0,
        },
        {
            "language": Language.JAVA,
            "files": ["pom.xml", "build.gradle", "build.gradle.kts"],
            "buildpack": LanguageDetectionService.BUILDPACK_URIS.get(Language.JAVA),
            "confidence": 1.0,
        },
        {
            "language": Language.PHP,
            "files": ["composer.json", "composer.lock"],
            "buildpack": LanguageDetectionService.BUILDPACK_URIS.get(Language.PHP),
            "confidence": 1.0,
        },
        {
            "language": Language.RUST,
            "files": ["Cargo.toml", "Cargo.lock"],
            "buildpack": LanguageDetectionService.BUILDPACK_URIS.get(Language.RUST),
            "confidence": 1.0,
        },
        {
            "language": Language.DOTNET,
            "files": ["*.csproj", "*.vbproj", "*.fsproj"],
            "buildpack": LanguageDetectionService.BUILDPACK_URIS.get(Language.DOTNET),
            "confidence": 0.9,
        },
    ]

    @staticmethod
    def detect(files_in_repo: list[str]) -> Optional[LanguageDetectionResult]:
        """Detect programming language from repository files

        Args:
            files_in_repo: List of file paths in the repository

        Returns:
            LanguageDetectionResult if language detected, None otherwise
        """
        files_lower = [f.lower() for f in files_in_repo]

        # Check each pattern in priority order
        for pattern in LanguageDetectionService.DETECTION_PATTERNS:
            detected_files = []
            for pattern_file in pattern["files"]:
                if pattern_file.startswith("*"):
                    # Glob pattern matching
                    extension = pattern_file[1:]  # e.g., ".csproj"
                    matching = [f for f in files_lower if f.endswith(extension)]
                    detected_files.extend(matching)
                else:
                    # Exact filename matching
                    if pattern_file.lower() in files_lower:
                        detected_files.append(pattern_file.lower())

            # If files detected, return the result
            if detected_files:
                result = LanguageDetectionResult(
                    language=pattern["language"],
                    buildpack=pattern["buildpack"] or "dockerfile",
                    confidence=pattern["confidence"],
                    detected_files=detected_files,
                )
                logger.info(
                    "language_detected",
                    language=result.language.value,
                    buildpack=result.buildpack,
                    files=detected_files,
                    confidence=result.confidence,
                )
                return result

        logger.warning("language_not_detected", files_in_repo_count=len(files_in_repo))
        return None

    @staticmethod
    def get_buildpack_uri(language: Language) -> Optional[str]:
        """Get Cloud Native Buildpack URI for a language

        Args:
            language: Programming language

        Returns:
            Buildpack URI string or None if no buildpack available
        """
        return LanguageDetectionService.BUILDPACK_URIS.get(language)

    @staticmethod
    def is_supported_language(language: Language) -> bool:
        """Check if a language is supported

        Args:
            language: Programming language to check

        Returns:
            True if supported, False otherwise
        """
        return language in LanguageDetectionService.BUILDPACK_URIS


class LanguageDetectionRepository:
    """Repository for cloning and analyzing Git repositories"""

    @staticmethod
    async def clone_repository(
        git_url: str,
        branch: str = "main",
        shallow: bool = True,
    ) -> Optional[str]:
        """Clone a Git repository (placeholder for async git clone)

        Args:
            git_url: Git repository URL
            branch: Branch to clone
            shallow: Whether to do shallow clone

        Returns:
            Local path to cloned repository, or None if clone failed
        """
        # TODO: Implement actual git clone using subprocess
        # This would need to:
        # 1. Create temp directory
        # 2. Run: git clone [--depth 1] -b {branch} {git_url} {temp_dir}
        # 3. Return temp_dir path
        logger.info("clone_repository_placeholder", git_url=git_url, branch=branch)
        return None

    @staticmethod
    async def list_files_in_repository(repo_path: str) -> list[str]:
        """List files in a cloned repository

        Args:
            repo_path: Local path to repository

        Returns:
            List of file paths relative to repo root
        """
        # TODO: Implement actual file listing
        # This would recursively list files in the repo directory
        logger.info("list_files_placeholder", repo_path=repo_path)
        return []

    @staticmethod
    async def cleanup_repository(repo_path: str) -> bool:
        """Clean up cloned repository

        Args:
            repo_path: Local path to repository

        Returns:
            True if cleanup successful, False otherwise
        """
        # TODO: Implement actual cleanup using shutil.rmtree
        logger.info("cleanup_repository_placeholder", repo_path=repo_path)
        return True
