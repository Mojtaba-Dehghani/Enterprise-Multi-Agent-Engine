import { matchPath } from "react-router-dom";

export type KasraCredential = {
  accessToken: string;
  expiresIn: number;
  refreshToken: string;
  tokenType: string;
};
export function getInfoFromUrl() {
  const path = window.location.pathname;
  const qs = window.location.search;

  const devConsoleMatch = matchPath(
    "dev-console/:parentResourceType/:parentResourceId/:resourceType/:resourceId/*",
    path
  );
  const legacyMatch = matchPath(
    "resource/:parentResourceType/:parentResourceId/:resourceType/:resourceTypeId/*",
    path
  );

  const matchComponent = devConsoleMatch ?? legacyMatch;

  let branchId = "00000000-0000-0000-0000-000000000000";

  if (qs) {
    const params = new URLSearchParams(qs);
    branchId = params.get("branchId") ?? "00000000-0000-0000-0000-000000000000";
  }

  const params = (matchComponent?.params ?? {}) as Record<
    string,
    string | undefined
  >;
  const parentResourceType = params.parentResourceType;
  const parentResourceId = params.parentResourceId;
  const resourceType = params.resourceType;
  const resourceId = params.resourceId ?? params.resourceTypeId;

  return {
    parentResourceType,
    parentResourceId,
    resourceType,
    resourceId,
    resourceTypeId: resourceId,
    branchId
  };
}
