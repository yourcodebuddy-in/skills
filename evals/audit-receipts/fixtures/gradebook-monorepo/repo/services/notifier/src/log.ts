type Fields = Record<string, unknown>;

const write = (level: string, message: string, fields: Fields): void => {
  process.stderr.write(`${JSON.stringify({ time: new Date().toISOString(), level, service: "notifier", message, ...fields })}\n`);
};

export const log = {
  info: (message: string, fields: Fields = {}): void => write("info", message, fields),
  error: (message: string, fields: Fields = {}): void => write("error", message, fields),
};
