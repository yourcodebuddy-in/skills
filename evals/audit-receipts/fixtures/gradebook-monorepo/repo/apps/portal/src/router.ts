export type Params = Record<string, string>;

type Route<H> = {
  method: string;
  parts: string[];
  handler: H;
};

export type Match<H> = { handler: H; params: Params } | { allowed: string[] } | null;

export const createRouter = <H>() => {
  const routes: Route<H>[] = [];

  const add = (method: string, path: string, handler: H): void => {
    routes.push({ method, parts: path.split("/").filter(Boolean), handler });
  };

  const matchPath = (route: Route<H>, parts: string[]): Params | null => {
    if (route.parts.length !== parts.length) {
      return null;
    }
    const params: Params = {};
    for (const [index, part] of route.parts.entries()) {
      const actual = parts[index]!;
      if (part.startsWith(":")) {
        params[part.slice(1)] = decodeURIComponent(actual);
      } else if (part !== actual) {
        return null;
      }
    }
    return params;
  };

  const match = (method: string, pathname: string): Match<H> => {
    const parts = pathname.split("/").filter(Boolean);
    const allowed: string[] = [];
    for (const route of routes) {
      const params = matchPath(route, parts);
      if (!params) {
        continue;
      }
      if (route.method === method) {
        return { handler: route.handler, params };
      }
      allowed.push(route.method);
    }
    return allowed.length > 0 ? { allowed } : null;
  };

  return { add, match };
};
