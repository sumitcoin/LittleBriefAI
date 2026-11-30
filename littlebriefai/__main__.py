"""Display the configured Little Brief daily content plan."""

import argparse
from pathlib import Path
import tomllib


CONTENT_TYPES = ("news", "quizzes", "stories", "facts")


def main() -> None:
    # python -m littlebriefai starts here. This command reads and displays the editorial plan.
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("config/content.toml"))
    args = parser.parse_args()

    try:
        # tomllib.load expects a binary stream, so "rb" opens the file for reading bytes.
        with args.config.open("rb") as config_file:
            config = tomllib.load(config_file)
    except (OSError, tomllib.TOMLDecodeError) as error:
        parser.error(f"Could not load {args.config}: {error}")

    # A set comparison ignores order and checks for both missing and unexpected content types.
    quotas = config.get("daily_quotas")
    if not isinstance(quotas, dict) or set(quotas) != set(CONTENT_TYPES):
        parser.error(f"Expected daily quotas for {', '.join(CONTENT_TYPES)}")

    for content_type in CONTENT_TYPES:
        quota = quotas[content_type]
        # bool is a subclass of int in Python. An exact type check keeps true and false out of quotas.
        if type(quota) is not int or quota < 0:
            parser.error(f"The quota for {content_type} must be a nonnegative integer")

    print("LittleBriefAI daily content plan")
    for content_type in CONTENT_TYPES:
        print(f"{content_type.title()}: {quotas[content_type]}")
    print(f"Total: {sum(quotas.values())} posts")
    # Older configuration files may contain only quotas, so these sections are optional.
    if "audience" in config:
        print(f"Age bands: {', '.join(config['audience']['age_bands'])}")
    if "topic_rotation" in config:
        print("Topic rotation")
        for day, topic in config["topic_rotation"].items():
            print(f"{day.title()}: {topic}")


if __name__ == "__main__":
    main()
