export interface ParsedArgs {
  command: string;
  positionals: string[];
  flags: Record<string, string | boolean>;
}

export function parseCliArgs(argv: readonly string[]): ParsedArgs {
  const positionals: string[] = [];
  const flags: Record<string, string | boolean> = {};
  for (let i = 0; i < argv.length; i += 1) {
    const token = argv[i];
    if (token.startsWith("--")) {
      const stripped = token.slice(2);
      const eqIdx = stripped.indexOf("=");
      if (eqIdx !== -1) {
        flags[stripped.slice(0, eqIdx)] = stripped.slice(eqIdx + 1);
      } else if (argv[i + 1] !== undefined && !argv[i + 1].startsWith("--")) {
        flags[stripped] = argv[i + 1];
        i += 1;
      } else {
        flags[stripped] = true;
      }
    } else {
      positionals.push(token);
    }
  }
  const [command = "help", ...rest] = positionals;
  return { command, positionals: rest, flags };
}

export function readStringFlag(flags: Record<string, string | boolean>, name: string, fallback?: string): string | undefined {
  return typeof flags[name] === "string" ? (flags[name] as string) : fallback;
}

export function readBooleanFlag(flags: Record<string, string | boolean>, name: string): boolean {
  return flags[name] === true || flags[name] === "true";
}
