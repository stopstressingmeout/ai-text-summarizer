

SIMPLE_ESCAPES = {
    "n": "\n",
    "t": "\t",
    "r": "\r",
    "b": "\b",
    "f": "\f",
    '"': '"',
    "\\": "\\",
    "/": "/",
}


class SummaryExtractor:

    TARGET_KEY = "summary"

    def __init__(self) -> None:
        self._depth = 0  
        self._expecting_key = False  
        self._current_key = ""  

        
        self._in_string = False
        self._string_role = "other"  
        self._key_chars: list[str] = []
        self._escape = False  
        self._hex_digits: str | None = None  
        self._high_surrogate: int | None = None  

    def feed(self, chunk: str) -> str:
        out: list[str] = []
        for ch in chunk:
            if self._in_string:
                self._handle_string_char(ch, out)
            else:
                self._handle_structure_char(ch)
        return "".join(out)

    def _handle_structure_char(self, ch: str) -> None:
        if ch == '"':
            self._in_string = True
            self._key_chars = []
            if self._depth == 1 and self._expecting_key:
                self._string_role = "key"
            elif (
                self._depth == 1
                and not self._expecting_key
                and self._current_key == self.TARGET_KEY
            ):
                self._string_role = "summary"
            else:
                self._string_role = "other"
        elif ch in "{[":
            self._depth += 1
            if ch == "{" and self._depth == 1:
                self._expecting_key = True
        elif ch in "}]":
            self._depth -= 1
        elif ch == ":" and self._depth == 1:
            self._expecting_key = False
        elif ch == "," and self._depth == 1:
            self._expecting_key = True
            self._current_key = ""

    def _handle_string_char(self, ch: str, out: list[str]) -> None:
        if self._hex_digits is not None:
            self._hex_digits += ch
            if len(self._hex_digits) == 4:
                try:
                    code = int(self._hex_digits, 16)
                    text = self._decode_code_unit(code)
                except ValueError:
                    text = "\ufffd"
                self._hex_digits = None
                self._emit(text, out)
            return

        if self._escape:
            self._escape = False
            if ch == "u":
                self._hex_digits = ""
            else:
                self._emit(SIMPLE_ESCAPES.get(ch, ch), out)
            return

        if ch == "\\":
            self._escape = True
        elif ch == '"':
            self._in_string = False
            if self._string_role == "key":
                self._current_key = "".join(self._key_chars)
        else:
            self._emit(ch, out)

    def _emit(self, text: str, out: list[str]) -> None:
        if self._string_role == "key":
            self._key_chars.append(text)
        elif self._string_role == "summary":
            out.append(text)

    def _decode_code_unit(self, code: int) -> str:
        if 0xD800 <= code <= 0xDBFF:
            self._high_surrogate = code
            return ""
        if 0xDC00 <= code <= 0xDFFF and self._high_surrogate is not None:
            high = self._high_surrogate
            self._high_surrogate = None
            return chr(0x10000 + ((high - 0xD800) << 10) + (code - 0xDC00))
        self._high_surrogate = None
        if 0xD800 <= code <= 0xDFFF:
            return "\ufffd"  
        return chr(code)