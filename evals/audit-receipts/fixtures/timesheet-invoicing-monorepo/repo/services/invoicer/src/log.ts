export interface Log {
  info: (message: string, fields?: Record<string, unknown>) => void;
  error: (message: string, fields?: Record<string, unknown>) => void;
}

export const jsonLog: Log = {
  info: (message, fields = {}) => console.log(JSON.stringify({ time: new Date().toISOString(), level: "info", message, ...fields })),
  error: (message, fields = {}) => console.error(JSON.stringify({ time: new Date().toISOString(), level: "error", message, ...fields })),
};
