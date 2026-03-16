import re

class ContextCompressor:
    """
    Strips non-essential content from source code to save tokens.
    Never removes actual code.
    """
    def compress(self, source: str, suffix: str) -> tuple[str, int]:
        """
        Compresses the source code by removing whitespace and comments.
        Returns (compressed_source, number_of_chars_removed).
        """
        if not source:
            return "", 0
            
        original_len = len(source)
        lines = source.splitlines()
        
        compressed_lines = []
        for line in lines:
            # 1. Strip trailing whitespace
            clean_line = line.rstrip()
            
            # 2. Skip extra blank lines (allow only one consecutive blank line)
            if not clean_line and compressed_lines and not compressed_lines[-1]:
                continue
                
            # 3. Strip divider comments
            # Matches lines like # ---, // ===, /* --- */, etc.
            if re.match(r'^\s*(#|//|/\*)\s*[-=_*]{3,}\s*(\*/)?\s*$', clean_line):
                continue
                
            # 4. Strip linting annotations
            # Python: # noqa, # type: ignore
            # JS/TS: // eslint-disable, // @ts-ignore
            clean_line = re.sub(r'\s*#\s*(noqa|type:\s*ignore).*$', '', clean_line)
            clean_line = re.sub(r'\s*//\s*(eslint-disable|@ts-ignore|@ts-nocheck).*$', '', clean_line)
            clean_line = re.sub(r'\s*/\*\s*(eslint-disable|@ts-ignore).*?\*/', '', clean_line)

            compressed_lines.append(clean_line)
            
        result = "\n".join(compressed_lines)
        if source.endswith("\n") and not result.endswith("\n"):
            result += "\n"
            
        reduction = original_len - len(result)
        return result, reduction
