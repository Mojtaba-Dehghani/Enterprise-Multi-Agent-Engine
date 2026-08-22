import type { Mutation, Query } from "@bdp-services/workspace-studio-workspace";
import { responseMiddleware } from "@bdp/graphql-middleware";
import type { TypedDocumentNode } from "@graphql-typed-document-node/core";
import { env } from "env.ts";
import { parse } from "graphql";
import {
  gql,
  GraphQLClient,
  type RequestOptions,
  type Variables
} from "graphql-request";

import { requestConfig } from "@/services/middleware";

const url = env.VITE_PUBLIC_API_URL + import.meta.env.VITE_WORKSPACE;

const studioWorkspaceInstance = new GraphQLClient(url, {
  responseMiddleware,
  ...requestConfig()
});

type QueryResponse<TKey extends keyof Query> = {
  [key in TKey]: Query[key];
};

type MutationResponse<TKey extends keyof Mutation> = {
  [key in TKey]: Mutation[key];
};

export function studioWorkspaceGqlQuery<
  TData extends keyof Query,
  TVariables = unknown
>(query: string): TypedDocumentNode<QueryResponse<TData>, TVariables> {
  return parse(gql`
    ${query}
  `);
}

export function studioWorkspaceGqlMutation<
  TData extends keyof Mutation,
  TVariables = unknown
>(query: string): TypedDocumentNode<MutationResponse<TData>, TVariables> {
  return parse(gql`
    ${query}
  `);
}

export async function studioWorkspaceClient<T = any, V extends Variables = Variables>(
  options: RequestOptions<V, T>,
): Promise<T> {
  return await studioWorkspaceInstance.request(options);
}
