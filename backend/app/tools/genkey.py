import base64
import os


def main() -> None:
    key = base64.b64encode(os.urandom(32)).decode("ascii")
    print(f"base64:{key}")


if __name__ == "__main__":
    main()
