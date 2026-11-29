export interface WorkspaceEvent {
  type: "timesheet.submitted" | "timesheet.approved";
  workspaceId: number;
  timesheetId: number;
  userEmail: string;
  weekStart: string;
}

/** Posts an event to the workspace's webhook, if it has one. */
export const notifyWorkspace = async (webhookUrl: string | null, event: WorkspaceEvent): Promise<void> => {
  if (!webhookUrl) {
    return;
  }
  const response = await fetch(webhookUrl, {
    method: "POST",
    headers: { "content-type": "application/json", "user-agent": "Quarterhour-Webhooks/1" },
    body: JSON.stringify(event),
  });
  if (!response.ok) {
    throw new Error(`webhook answered ${response.status}`);
  }
};
