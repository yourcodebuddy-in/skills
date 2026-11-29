// A tagged template that escapes every value it is given, unless the value is already Html.

export type Html = { readonly html: string };

const ESCAPES: Record<string, string> = {
  "&": "&amp;",
  "<": "&lt;",
  ">": "&gt;",
  '"': "&quot;",
  "'": "&#39;",
};

export const escapeHtml = (value: string): string => value.replace(/[&<>"']/g, (char) => ESCAPES[char] ?? char);

const render = (value: unknown): string => {
  if (value === null || value === undefined || value === false) {
    return "";
  }
  if (Array.isArray(value)) {
    return value.map(render).join("");
  }
  if (typeof value === "object" && "html" in value) {
    return String((value as Html).html);
  }
  return escapeHtml(String(value));
};

export const html = (strings: TemplateStringsArray, ...values: unknown[]): Html => ({
  html: strings.reduce((out, string, index) => out + string + (index < values.length ? render(values[index]) : ""), ""),
});
