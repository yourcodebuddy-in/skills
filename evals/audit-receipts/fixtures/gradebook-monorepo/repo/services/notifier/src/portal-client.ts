import type { Category, FeedItem, GradebookAssignment, GradebookStudent, GradebookSubmission } from "@markbook/scoring";
import type { NotifierConfig } from "./config.ts";

export type FeedPage = { items: FeedItem[]; cursor: string; more: boolean };

export type SchoolExport = {
  school: { id: number; name: string };
  categories: Category[];
  students: GradebookStudent[];
  assignments: GradebookAssignment[];
  submissions: GradebookSubmission[];
};

const FEED_PAGE_SIZE = 200;

const getJson = async <T>(config: NotifierConfig, path: string): Promise<T> => {
  const response = await fetch(`${config.portalUrl}${path}`, {
    headers: { authorization: `Bearer ${config.feedToken}` },
    signal: AbortSignal.timeout(config.requestTimeoutMs),
  });
  if (!response.ok) {
    throw new Error(`GET ${path} returned ${response.status}: ${await response.text()}`);
  }
  return (await response.json()) as T;
};

export const fetchFeed = (config: NotifierConfig, cursor: string): Promise<FeedPage> =>
  getJson(config, `/internal/feed?limit=${FEED_PAGE_SIZE}&cursor=${encodeURIComponent(cursor)}`);

export const fetchSchoolExport = (config: NotifierConfig, schoolId: number): Promise<SchoolExport> =>
  getJson(config, `/internal/export?school=${schoolId}`);
