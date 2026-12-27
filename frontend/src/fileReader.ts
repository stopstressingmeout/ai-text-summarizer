import { MAX_TEXT_LENGTH } from "./types";

export const MAX_FILE_BYTES = 200 * 1024; // 200 KB
export const ACCEPTED_EXTENSIONS = [".txt", ".md", ".markdown"];

export const FILE_INPUT_ACCEPT = ".txt,.md,.markdown,text/plain,text/markdown";

export class FileLoadError extends Error {}

export interface LoadedFile {
  name: string;
  text: string;
  truncated: boolean;
}

function hasAcceptedExtension(name: string): boolean {
  const lower = name.toLowerCase();
  return ACCEPTED_EXTENSIONS.some((extension) => lower.endsWith(extension));
}

export function prepareFileText(raw: string): { text: string; truncated: boolean } {
  let text = raw.replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n");

  if (text.includes("\u0000") || text.includes("\uFFFD")) {
    throw new FileLoadError("That file doesn't look like plain UTF-8 text.");
  }

  text = text.trim();
  if (text.length === 0) {
    throw new FileLoadError("That file is empty.");
  }

  let truncated = false;
  if (text.length > MAX_TEXT_LENGTH) {
    truncated = true;
    let end = MAX_TEXT_LENGTH;

    const lastCode = text.charCodeAt(end - 1);
    if (lastCode >= 0xd800 && lastCode <= 0xdbff) {
      end -= 1;
    }
    text = text.slice(0, end).trimEnd();
  }

  return { text, truncated };
}

export async function readTextFile(file: File): Promise<LoadedFile> {
  if (!hasAcceptedExtension(file.name)) {
    throw new FileLoadError("Please choose a .txt or .md file.");
  }
  if (file.size === 0) {
    throw new FileLoadError("That file is empty.");
  }
  if (file.size > MAX_FILE_BYTES) {
    throw new FileLoadError(
      `That file is too large. The limit is ${MAX_FILE_BYTES / 1024} KB.`,
    );
  }

  let raw: string;
  try {
    raw = await file.text();
  } catch (error) {
    throw new FileLoadError("Could not read that file.", { cause: error });
  }

  const { text, truncated } = prepareFileText(raw);
  return { name: file.name, text, truncated };
}