export interface SubStatuses {
  subject: null | string;
  subStatusCode: number;
  message: string;
}

export interface BaseResponseSchema {
  statusCode: number;
  message: string;
  subStatuses: SubStatuses[];
}

export type ElementType = "PUBLIC" | "ENTITY" | "CUSTOM" | "LOW_CODE" | "ROOT";
