import { getInfoFromUrl } from "@/configs/graphQl";

const APP_LOCALE = "fa";

export function getAppGraphQLHeaders(): Record<string, string> {
  const {
    parentResourceId = "",
    parentResourceType = "",
    resourceType = "",
    resourceTypeId = "",
    branchId = ""
  } = getInfoFromUrl();
  return {
    "Accept-Language": APP_LOCALE,
    "branch-id": branchId,
    "resource-ref-id":
      resourceTypeId === "new" ? parentResourceId : resourceTypeId,
    "resource-type":
      resourceTypeId === "new" ? parentResourceType : resourceType
  };
}

export const appGraphQLFetch: typeof fetch = (input, init) => {
  const headers = new Headers(init?.headers);
  for (const [key, value] of Object.entries(getAppGraphQLHeaders())) {
    headers.set(key, value);
  }
  return globalThis.fetch(input, { ...init, headers });
};

interface AppGraphQLClientConfig {
  credentials: "include" | "same-origin" | "omit";
  fetch: typeof fetch;
  headers: HeadersInit;
}

export const requestConfig: () => AppGraphQLClientConfig = () => ({
  credentials: "include",
  fetch: appGraphQLFetch,
  headers: getAppGraphQLHeaders()
});
