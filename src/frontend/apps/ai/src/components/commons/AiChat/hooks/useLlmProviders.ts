import { useQuery } from "@tanstack/react-query";
import {
  ServiceTypeEnum,
  SystemTypeEnum
} from "@bdp-services/workspace-studio-workspace";

import type { ProviderOption } from "../types";
import { IntegrationConfigListQuery } from "../services/integrationConfigList.api";

export function useLlmProviders() {
  return useQuery({
    queryKey: [
      "integrationConfigList",
      SystemTypeEnum.Integration,
      ServiceTypeEnum.Llm
    ],
    queryFn: () =>
      IntegrationConfigListQuery({
        page: 1,
        pageSize: 100,
        systemType: SystemTypeEnum.Integration
        // serviceType: ServiceTypeEnum.Llm
      }),
    select: (
      response
    ): {
      llmProviders: ProviderOption[];
      figmaProviders: ProviderOption[];
    } => {
      const items = response?.data?.items ?? [];
      return {
        llmProviders: items
          .filter(
            (item) => item.isactive && item.serviceType === ServiceTypeEnum.Llm
          )
          .map((item) => ({
            guid: item.guid,
            title: item.title || item.systemTitle,
            baseUrl: item.config?.llm?.url ?? "",
            accessToken: item.config?.llm?.token ?? null
          })),
        figmaProviders: items
          .filter(
            (item) =>
              item.isactive && item.serviceType === ServiceTypeEnum.Figma
          )
          .map((item) => ({
            guid: item.guid,
            title: item.title || item.systemTitle,
            baseUrl: null,
            accessToken: item.config?.figma?.accessToken ?? null
          }))
      };
    },
    staleTime: 5 * 60 * 1000
  });
}
