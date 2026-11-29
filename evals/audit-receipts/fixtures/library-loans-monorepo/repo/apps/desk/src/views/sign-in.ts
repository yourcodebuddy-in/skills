import { html } from "./html.ts";
import { notice, page } from "./layout.ts";

export const signInPage = (error: string | null = null): string =>
  page(
    "Sign in",
    html`<h1>Sign in</h1>
${notice(error, "error")}
<form method="post" action="/sign-in">
  <label>Staff number <input name="staffNumber" autocomplete="username" required></label>
  <label>Password <input name="password" type="password" autocomplete="current-password" required></label>
  <button>Sign in</button>
</form>`,
  );
