import {
  studioWorkspaceClient,
  studioWorkspaceGqlQuery
} from "@/services/workspaceClient";
import type {
  IntegrationConfigListQueryInput,
  Query
} from "@bdp-services/workspace-studio-workspace";

const INTEGRATION_CONFIG_LIST =
  studioWorkspaceGqlQuery<"IntegrationConfig_List">(`
  query ($input: IntegrationConfigListQueryInput!) {
    IntegrationConfig_List(input: $input) {
      data {
        items {
          guid
          title
          systemTitle
          isactive
          serviceType
          config {
            llm {
              url
              token
            }
            figma {
              accessToken
            }
          }
        }
        totalCount
      }
      statusCode
      message
      subStatuses {
        subject
        subStatusCode
        message
      }
    }
  }
`);

export async function IntegrationConfigListQuery(
  input: IntegrationConfigListQueryInput
): Promise<Query["IntegrationConfig_List"]> {
  const result = await studioWorkspaceClient({
    document: INTEGRATION_CONFIG_LIST,
    variables: { input }
  });
  return result.IntegrationConfig_List;
}
