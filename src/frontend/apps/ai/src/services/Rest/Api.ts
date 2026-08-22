/* eslint-disable */
/* tslint:disable */
// @ts-nocheck
/*
 * ---------------------------------------------------------------
 * ## THIS FILE WAS GENERATED VIA SWAGGER-TYPESCRIPT-API        ##
 * ##                                                           ##
 * ## AUTHOR: acacode                                           ##
 * ## SOURCE: https://github.com/acacode/swagger-typescript-api ##
 * ---------------------------------------------------------------
 */

/** ApiGroupQueryRequest */
export interface ApiGroupQueryRequest {
  /** Llm Base Url */
  llm_base_url?: string | null;
  /** Llm Api Key */
  llm_api_key?: string | null;
  /** Llm Model */
  llm_model?: string | null;
  /** Figma Token */
  figma_token?: string | null;
  /** Files */
  files?: UploadedFile[] | null;
  /** Prompt */
  prompt: string;
  /** Bounded Context Id */
  bounded_context_id?: string | null;
  /** Thread Id */
  thread_id?: string | null;
}

/** ApiServiceQueryRequest */
export interface ApiServiceQueryRequest {
  /** Llm Base Url */
  llm_base_url?: string | null;
  /** Llm Api Key */
  llm_api_key?: string | null;
  /** Llm Model */
  llm_model?: string | null;
  /** Figma Token */
  figma_token?: string | null;
  /** Files */
  files?: UploadedFile[] | null;
  /**
   * Prompt
   * @default ""
   */
  prompt?: string;
  /** App Id */
  app_id?: string | null;
  /** Swagger */
  swagger?: Record<string, any> | string | null;
  /** Thread Id */
  thread_id?: string | null;
}

/** AppQueryRequest */
export interface AppQueryRequest {
  /** Llm Base Url */
  llm_base_url?: string | null;
  /** Llm Api Key */
  llm_api_key?: string | null;
  /** Llm Model */
  llm_model?: string | null;
  /** Figma Token */
  figma_token?: string | null;
  /** Files */
  files?: UploadedFile[] | null;
  /** Agent | plan | ask */
  behavior_mode?: "agent" | "plan" | "ask";
  /** Prompt */
  prompt: string;
  /** Thread Id */
  thread_id?: string | null;
}

/** BoundedContextQueryRequest */
export interface BoundedContextQueryRequest {
  /** Llm Base Url */
  llm_base_url?: string | null;
  /** Llm Api Key */
  llm_api_key?: string | null;
  /** Llm Model */
  llm_model?: string | null;
  /** Figma Token */
  figma_token?: string | null;
  /** Files */
  files?: UploadedFile[] | null;
  /** Prompt */
  prompt: string;
  /** Microservice Id */
  microservice_id?: string | null;
  /** Thread Id */
  thread_id?: string | null;
}

/** CaseTypeQueryRequest */
export interface CaseTypeQueryRequest {
  /** Llm Base Url */
  llm_base_url?: string | null;
  /** Llm Api Key */
  llm_api_key?: string | null;
  /** Llm Model */
  llm_model?: string | null;
  /** Figma Token */
  figma_token?: string | null;
  /** Files */
  files?: UploadedFile[] | null;
  /** Prompt */
  prompt: string;
  /** Bounded Context Id */
  bounded_context_id?: string | null;
  /** Main Entity Id */
  main_entity_id?: string | null;
  /** Thread Id */
  thread_id?: string | null;
}

/** ComponentCreateQueryRequest */
export interface ComponentCreateQueryRequest {
  /** Llm Base Url */
  llm_base_url?: string | null;
  /** Llm Api Key */
  llm_api_key?: string | null;
  /** Llm Model */
  llm_model?: string | null;
  /** Figma Token */
  figma_token?: string | null;
  /** Files */
  files?: UploadedFile[] | null;
  /** Prompt */
  prompt: string;
  /** App Id */
  app_id?: string | null;
  /** Thread Id */
  thread_id?: string | null;
}

/** ComponentQueryRequest */
export interface ComponentQueryRequest {
  /** Llm Base Url */
  llm_base_url?: string | null;
  /** Llm Api Key */
  llm_api_key?: string | null;
  /** Llm Model */
  llm_model?: string | null;
  /** Figma Token */
  figma_token?: string | null;
  /** Files */
  files?: UploadedFile[] | null;
  /** Prompt */
  prompt: string;
  /**
   * Component Id
   * @minLength 1
   */
  component_id: string;
  /** Thread Id */
  thread_id?: string | null;
}

/** DesignSystemQueryRequest */
export interface DesignSystemQueryRequest {
  /** Llm Base Url */
  llm_base_url?: string | null;
  /** Llm Api Key */
  llm_api_key?: string | null;
  /** Llm Model */
  llm_model?: string | null;
  /** Figma Token */
  figma_token?: string | null;
  /** Files */
  files?: UploadedFile[] | null;
  /** Prompt */
  prompt: string;
  /** Thread Id */
  thread_id?: string | null;
}

/** EntityQueryRequest */
export interface EntityQueryRequest {
  /** Llm Base Url */
  llm_base_url?: string | null;
  /** Llm Api Key */
  llm_api_key?: string | null;
  /** Llm Model */
  llm_model?: string | null;
  /** Figma Token */
  figma_token?: string | null;
  /** Files */
  files?: UploadedFile[] | null;
  /** Prompt */
  prompt: string;
  /** Bounded Context Id */
  bounded_context_id?: string | null;
  /** Thread Id */
  thread_id?: string | null;
}

/** HTTPValidationError */
export interface HTTPValidationError {
  /** Detail */
  detail?: ValidationError[];
}

/** MicroserviceQueryRequest */
export interface MicroserviceQueryRequest {
  /** Llm Base Url */
  llm_base_url?: string | null;
  /** Llm Api Key */
  llm_api_key?: string | null;
  /** Llm Model */
  llm_model?: string | null;
  /** Figma Token */
  figma_token?: string | null;
  /** Files */
  files?: UploadedFile[] | null;
  /** Prompt */
  prompt: string;
  /** Project Id */
  project_id?: string | null;
  /** Thread Id */
  thread_id?: string | null;
}

/** OperationQueryRequest */
export interface OperationQueryRequest {
  /** Llm Base Url */
  llm_base_url?: string | null;
  /** Llm Api Key */
  llm_api_key?: string | null;
  /** Llm Model */
  llm_model?: string | null;
  /** Figma Token */
  figma_token?: string | null;
  /** Files */
  files?: UploadedFile[] | null;
  /** Prompt */
  prompt: string;
  /** Api Group Id */
  api_group_id?: string | null;
  /** Thread Id */
  thread_id?: string | null;
}

/** ProductQueryRequest */
export interface ProductQueryRequest {
  /** Llm Base Url */
  llm_base_url?: string | null;
  /** Llm Api Key */
  llm_api_key?: string | null;
  /** Llm Model */
  llm_model?: string | null;
  /** Figma Token */
  figma_token?: string | null;
  /** Files */
  files?: UploadedFile[] | null;
  /** Prompt */
  prompt: string;
  /** Project Id */
  project_id?: string | null;
  /** Thread Id */
  thread_id?: string | null;
}

/** ProjectQueryRequest */
export interface ProjectQueryRequest {
  /** Llm Base Url */
  llm_base_url?: string | null;
  /** Llm Api Key */
  llm_api_key?: string | null;
  /** Llm Model */
  llm_model?: string | null;
  /** Figma Token */
  figma_token?: string | null;
  /** Files */
  files?: UploadedFile[] | null;
  /** Prompt */
  prompt: string;
  /** Thread Id */
  thread_id?: string | null;
}

/** QueryResponse */
export interface QueryResponse {
  /** Thread Id */
  thread_id: string;
  /** Out */
  out: string;
  /** Result */
  result?: null;
}

/**
 * UploadedFile
 * A user-uploaded file. Only the upload-session id travels in the request;
 * the agent's tools fetch the bytes internally by that id (never the content).
 */
export interface UploadedFile {
  /** Session Id */
  session_id: string;
  /**
   * Name
   * @default ""
   */
  name?: string;
  /**
   * Mime
   * @default ""
   */
  mime?: string;
}

/** ValidationError */
export interface ValidationError {
  /** Location */
  loc: (string | number)[];
  /** Message */
  msg: string;
  /** Error Type */
  type: string;
}

/** WorkflowQueryRequest */
export interface WorkflowQueryRequest {
  /** Llm Base Url */
  llm_base_url?: string | null;
  /** Llm Api Key */
  llm_api_key?: string | null;
  /** Llm Model */
  llm_model?: string | null;
  /** Figma Token */
  figma_token?: string | null;
  /** Files */
  files?: UploadedFile[] | null;
  /** Prompt */
  prompt: string;
  /** Bounded Context Id */
  bounded_context_id?: string | null;
  /** Microservice Id */
  microservice_id?: string | null;
  /** Thread Id */
  thread_id?: string | null;
}

export type QueryParamsType = Record<string | number, any>;
export type ResponseFormat = keyof Omit<Body, "body" | "bodyUsed">;

export interface FullRequestParams extends Omit<RequestInit, "body"> {
  /** set parameter to `true` for call `securityWorker` for this request */
  secure?: boolean;
  /** request path */
  path: string;
  /** content type of request body */
  type?: ContentType;
  /** query params */
  query?: QueryParamsType;
  /** format of response (i.e. response.json() -> format: "json") */
  format?: ResponseFormat;
  /** request body */
  body?: unknown;
  /** base url */
  baseUrl?: string;
  /** request cancellation token */
  cancelToken?: CancelToken;
}

export type RequestParams = Omit<
  FullRequestParams,
  "body" | "method" | "query" | "path"
>;

export interface ApiConfig<SecurityDataType = unknown> {
  baseUrl?: string;
  baseApiParams?: Omit<RequestParams, "baseUrl" | "cancelToken" | "signal">;
  securityWorker?: (
    securityData: SecurityDataType | null,
  ) => Promise<RequestParams | void> | RequestParams | void;
  customFetch?: typeof fetch;
}

export interface HttpResponse<D extends unknown, E extends unknown = unknown>
  extends Response {
  data: D;
  error: E;
}

type CancelToken = Symbol | string | number;

export enum ContentType {
  Json = "application/json",
  JsonApi = "application/vnd.api+json",
  FormData = "multipart/form-data",
  UrlEncoded = "application/x-www-form-urlencoded",
  Text = "text/plain",
}

export class HttpClient<SecurityDataType = unknown> {
  public baseUrl: string = "";
  private securityData: SecurityDataType | null = null;
  private securityWorker?: ApiConfig<SecurityDataType>["securityWorker"];
  private abortControllers = new Map<CancelToken, AbortController>();
  private customFetch = (...fetchParams: Parameters<typeof fetch>) =>
    fetch(...fetchParams);

  private baseApiParams: RequestParams = {
    credentials: "same-origin",
    headers: {},
    redirect: "follow",
    referrerPolicy: "no-referrer",
  };

  constructor(apiConfig: ApiConfig<SecurityDataType> = {}) {
    Object.assign(this, apiConfig);
  }

  public setSecurityData = (data: SecurityDataType | null) => {
    this.securityData = data;
  };

  protected encodeQueryParam(key: string, value: any) {
    const encodedKey = encodeURIComponent(key);
    return `${encodedKey}=${encodeURIComponent(typeof value === "number" ? value : `${value}`)}`;
  }

  protected addQueryParam(query: QueryParamsType, key: string) {
    return this.encodeQueryParam(key, query[key]);
  }

  protected addArrayQueryParam(query: QueryParamsType, key: string) {
    const value = query[key];
    return value.map((v: any) => this.encodeQueryParam(key, v)).join("&");
  }

  protected toQueryString(rawQuery?: QueryParamsType): string {
    const query = rawQuery || {};
    const keys = Object.keys(query).filter(
      (key) => "undefined" !== typeof query[key],
    );
    return keys
      .map((key) =>
        Array.isArray(query[key])
          ? this.addArrayQueryParam(query, key)
          : this.addQueryParam(query, key),
      )
      .join("&");
  }

  protected addQueryParams(rawQuery?: QueryParamsType): string {
    const queryString = this.toQueryString(rawQuery);
    return queryString ? `?${queryString}` : "";
  }

  private contentFormatters: Record<ContentType, (input: any) => any> = {
    [ContentType.Json]: (input: any) =>
      input !== null && (typeof input === "object" || typeof input === "string")
        ? JSON.stringify(input)
        : input,
    [ContentType.JsonApi]: (input: any) =>
      input !== null && (typeof input === "object" || typeof input === "string")
        ? JSON.stringify(input)
        : input,
    [ContentType.Text]: (input: any) =>
      input !== null && typeof input !== "string"
        ? JSON.stringify(input)
        : input,
    [ContentType.FormData]: (input: any) => {
      if (input instanceof FormData) {
        return input;
      }

      return Object.keys(input || {}).reduce((formData, key) => {
        const property = input[key];
        formData.append(
          key,
          property instanceof Blob
            ? property
            : typeof property === "object" && property !== null
              ? JSON.stringify(property)
              : `${property}`,
        );
        return formData;
      }, new FormData());
    },
    [ContentType.UrlEncoded]: (input: any) => this.toQueryString(input),
  };

  protected mergeRequestParams(
    params1: RequestParams,
    params2?: RequestParams,
  ): RequestParams {
    return {
      ...this.baseApiParams,
      ...params1,
      ...(params2 || {}),
      headers: {
        ...(this.baseApiParams.headers || {}),
        ...(params1.headers || {}),
        ...((params2 && params2.headers) || {}),
      },
    };
  }

  protected createAbortSignal = (
    cancelToken: CancelToken,
  ): AbortSignal | undefined => {
    if (this.abortControllers.has(cancelToken)) {
      const abortController = this.abortControllers.get(cancelToken);
      if (abortController) {
        return abortController.signal;
      }
      return void 0;
    }

    const abortController = new AbortController();
    this.abortControllers.set(cancelToken, abortController);
    return abortController.signal;
  };

  public abortRequest = (cancelToken: CancelToken) => {
    const abortController = this.abortControllers.get(cancelToken);

    if (abortController) {
      abortController.abort();
      this.abortControllers.delete(cancelToken);
    }
  };

  public request = async <T = any, E = any>({
    body,
    secure,
    path,
    type,
    query,
    format,
    baseUrl,
    cancelToken,
    ...params
  }: FullRequestParams): Promise<HttpResponse<T, E>> => {
    const secureParams =
      ((typeof secure === "boolean" ? secure : this.baseApiParams.secure) &&
        this.securityWorker &&
        (await this.securityWorker(this.securityData))) ||
      {};
    const requestParams = this.mergeRequestParams(params, secureParams);
    const queryString = query && this.toQueryString(query);
    const payloadFormatter = this.contentFormatters[type || ContentType.Json];
    const responseFormat = format || requestParams.format;

    return this.customFetch(
      `${baseUrl || this.baseUrl || ""}${path}${queryString ? `?${queryString}` : ""}`,
      {
        ...requestParams,
        headers: {
          ...(requestParams.headers || {}),
          ...(type && type !== ContentType.FormData
            ? { "Content-Type": type }
            : {}),
        },
        signal:
          (cancelToken
            ? this.createAbortSignal(cancelToken)
            : requestParams.signal) || null,
        body:
          typeof body === "undefined" || body === null
            ? null
            : payloadFormatter(body),
      },
    ).then(async (response) => {
      const r = response as HttpResponse<T, E>;
      r.data = null as unknown as T;
      r.error = null as unknown as E;

      const responseToParse = responseFormat ? response.clone() : response;
      const data = !responseFormat
        ? r
        : await responseToParse[responseFormat]()
            .then((data) => {
              if (r.ok) {
                r.data = data;
              } else {
                r.error = data;
              }
              return r;
            })
            .catch((e) => {
              r.error = e;
              return r;
            });

      if (cancelToken) {
        this.abortControllers.delete(cancelToken);
      }

      if (!response.ok) throw data;
      return data;
    });
  };
}

/**
 * @title FastAPI
 * @version 0.1.0
 */
export class Api<
  SecurityDataType extends unknown,
> extends HttpClient<SecurityDataType> {
  /**
   * No description
   *
   * @tags meta
   * @name RootHealthFrontGet
   * @summary Root Health
   * @request GET:/
   */
  rootHealthFrontGet = (params: RequestParams = {}) =>
    this.request<any, any>({
      path: `/`,
      method: "GET",
      format: "json",
      ...params,
    });

  health = {
    /**
     * No description
     *
     * @tags meta
     * @name HealthFrontHealthGet
     * @summary Health
     * @request GET:/health
     */
    healthFrontHealthGet: (params: RequestParams = {}) =>
      this.request<any, any>({
        path: `/health`,
        method: "GET",
        format: "json",
        ...params,
      }),
  };
  graphs = {
    /**
     * No description
     *
     * @tags meta
     * @name GraphsFrontGraphsGet
     * @summary Graphs
     * @request GET:/graphs
     */
    graphsFrontGraphsGet: (params: RequestParams = {}) =>
      this.request<any, any>({
        path: `/graphs`,
        method: "GET",
        format: "json",
        ...params,
      }),
  };
  log = {
    /**
     * @description Proxy upstream tool-call log from the matching Tools microservice.
     *
     * @tags log
     * @name GetToolCallLogFrontLogToolCallServiceToolCallIdGet
     * @summary Get Tool Call Log
     * @request GET:/log/tool-call/{service}/{tool_call_id}
     */
    getToolCallLogFrontLogToolCallServiceToolCallIdGet: (
      service: string,
      toolCallId: string,
      params: RequestParams = {},
    ) =>
      this.request<any, HTTPValidationError>({
        path: `/log/tool-call/${service}/${toolCallId}`,
        method: "GET",
        format: "json",
        ...params,
      }),

    /**
     * @description Return the agent trace log for a chat thread. File: `logs/runs/{thread_id}.trace.log` (same naming as AgentRunLogger).
     *
     * @tags log
     * @name GetThreadTraceLogFrontLogThreadIdGet
     * @summary Get Thread Trace Log
     * @request GET:/log/{thread_id}
     */
    getThreadTraceLogFrontLogThreadIdGet: (
      threadId: string,
      params: RequestParams = {},
    ) =>
      this.request<string, HTTPValidationError>({
        path: `/log/${threadId}`,
        method: "GET",
        ...params,
      }),
  };
  component = {
    /**
     * @description چت در سطح یک کامپوننت موجود — element، state، property، event.
     *
     * @tags component-design
     * @name ComponentDesignQueryFrontComponentDesignQueryPost
     * @summary Component Design Query
     * @request POST:/component/design/query
     */
    componentDesignQueryFrontComponentDesignQueryPost: (
      data: ComponentQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<QueryResponse, HTTPValidationError>({
        path: `/component/design/query`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),

    /**
     * @description استریم SSE برای طراحی داخل کامپوننت موجود.
     *
     * @tags component-design
     * @name ComponentDesignStreamQueryFrontComponentDesignStreamqueryPost
     * @summary Component Design Stream Query
     * @request POST:/component/design/streamquery
     */
    componentDesignStreamQueryFrontComponentDesignStreamqueryPost: (
      data: ComponentQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<any, HTTPValidationError>({
        path: `/component/design/streamquery`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),

    /**
     * @description چت برای کامپوننت custom-code — خواندن و ویرایش سورس کد.
     *
     * @tags component-code
     * @name ComponentCodeQueryFrontComponentCodeQueryPost
     * @summary Component Code Query
     * @request POST:/component/code/query
     */
    componentCodeQueryFrontComponentCodeQueryPost: (
      data: ComponentQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<QueryResponse, HTTPValidationError>({
        path: `/component/code/query`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),

    /**
     * @description استریم SSE برای کامپوننت custom-code.
     *
     * @tags component-code
     * @name ComponentCodeStreamQueryFrontComponentCodeStreamqueryPost
     * @summary Component Code Stream Query
     * @request POST:/component/code/streamquery
     */
    componentCodeStreamQueryFrontComponentCodeStreamqueryPost: (
      data: ComponentQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<any, HTTPValidationError>({
        path: `/component/code/streamquery`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),

    /**
     * @description چت در سطح ساخت کامپوننت — ایجاد کامپوننت/صفحه/لیاوت و طراحی داخل آن.
     *
     * @tags component-create
     * @name ComponentCreateQueryFrontComponentCreateQueryPost
     * @summary Component Create Query
     * @request POST:/component/create/query
     */
    componentCreateQueryFrontComponentCreateQueryPost: (
      data: ComponentCreateQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<QueryResponse, HTTPValidationError>({
        path: `/component/create/query`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),

    /**
     * @description استریم SSE برای جریان ساخت کامپوننت (کاتالوگ + طراحی کامپوننت).
     *
     * @tags component-create
     * @name ComponentCreateStreamQueryFrontComponentCreateStreamqueryPost
     * @summary Component Create Stream Query
     * @request POST:/component/create/streamquery
     */
    componentCreateStreamQueryFrontComponentCreateStreamqueryPost: (
      data: ComponentCreateQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<any, HTTPValidationError>({
        path: `/component/create/streamquery`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),
  };
  project = {
    /**
     * @description چت در سطح پروژه — ساخت/ویرایش project و سپس product/app.
     *
     * @tags project
     * @name ProjectQueryFrontProjectQueryPost
     * @summary Project Query
     * @request POST:/project/query
     */
    projectQueryFrontProjectQueryPost: (
      data: ProjectQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<QueryResponse, HTTPValidationError>({
        path: `/project/query`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),

    /**
     * @description استریم SSE برای جریان سطح project.
     *
     * @tags project
     * @name ProjectStreamQueryFrontProjectStreamqueryPost
     * @summary Project Stream Query
     * @request POST:/project/streamquery
     */
    projectStreamQueryFrontProjectStreamqueryPost: (
      data: ProjectQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<any, HTTPValidationError>({
        path: `/project/streamquery`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),
  };
  product = {
    /**
     * @description چت در سطح product — ساخت/ویرایش product و سپس app.
     *
     * @tags product
     * @name ProductQueryFrontProductQueryPost
     * @summary Product Query
     * @request POST:/product/query
     */
    productQueryFrontProductQueryPost: (
      data: ProductQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<QueryResponse, HTTPValidationError>({
        path: `/product/query`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),

    /**
     * @description استریم SSE برای جریان سطح product.
     *
     * @tags product
     * @name ProductStreamQueryFrontProductStreamqueryPost
     * @summary Product Stream Query
     * @request POST:/product/streamquery
     */
    productStreamQueryFrontProductStreamqueryPost: (
      data: ProductQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<any, HTTPValidationError>({
        path: `/product/streamquery`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),
  };
  app = {
    /**
     * @description چت در سطح اپ — ساخت/ویرایش اپ و سپس ادامهٔ ساخت داخل اپ.
     *
     * @tags app
     * @name AppQueryFrontAppQueryPost
     * @summary App Query
     * @request POST:/app/query
     */
    appQueryFrontAppQueryPost: (
      data: AppQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<QueryResponse, HTTPValidationError>({
        path: `/app/query`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),

    /**
     * @description استریم SSE برای جریان سطح اپ (ساخت/ویرایش اپ + ساخت داخل اپ).
     *
     * @tags app
     * @name AppStreamQueryFrontAppStreamqueryPost
     * @summary App Stream Query
     * @request POST:/app/streamquery
     */
    appStreamQueryFrontAppStreamqueryPost: (
      data: AppQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<any, HTTPValidationError>({
        path: `/app/streamquery`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),
  };
  designSystem = {
    /**
     * @description چت سطح Design System — ساخت/ویرایش تم، رنگ و variant.
     *
     * @tags design-system
     * @name DesignSystemQueryFrontDesignSystemQueryPost
     * @summary Design System Query
     * @request POST:/design-system/query
     */
    designSystemQueryFrontDesignSystemQueryPost: (
      data: DesignSystemQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<QueryResponse, HTTPValidationError>({
        path: `/design-system/query`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),

    /**
     * @description استریم SSE برای جریان Design System.
     *
     * @tags design-system
     * @name DesignSystemStreamQueryFrontDesignSystemStreamqueryPost
     * @summary Design System Stream Query
     * @request POST:/design-system/streamquery
     */
    designSystemStreamQueryFrontDesignSystemStreamqueryPost: (
      data: DesignSystemQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<any, HTTPValidationError>({
        path: `/design-system/streamquery`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),
  };
  microservice = {
    /**
     * @description چت در سطح میکروسرویس — ساخت/ویرایش میکروسرویس و مدل دامنه.
     *
     * @tags microservice
     * @name MicroserviceQueryFrontMicroserviceQueryPost
     * @summary Microservice Query
     * @request POST:/microservice/query
     */
    microserviceQueryFrontMicroserviceQueryPost: (
      data: MicroserviceQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<QueryResponse, HTTPValidationError>({
        path: `/microservice/query`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),

    /**
     * @description استریم SSE برای جریان سطح میکروسرویس.
     *
     * @tags microservice
     * @name MicroserviceStreamQueryFrontMicroserviceStreamqueryPost
     * @summary Microservice Stream Query
     * @request POST:/microservice/streamquery
     */
    microserviceStreamQueryFrontMicroserviceStreamqueryPost: (
      data: MicroserviceQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<any, HTTPValidationError>({
        path: `/microservice/streamquery`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),
  };
  boundedContext = {
    /**
     * @description چت در سطح حوزه کسب‌وکار — ساخت/ویرایش bounded context و زیرمجموعه‌ها.
     *
     * @tags bounded-context
     * @name BoundedContextQueryFrontBoundedContextQueryPost
     * @summary Bounded Context Query
     * @request POST:/bounded-context/query
     */
    boundedContextQueryFrontBoundedContextQueryPost: (
      data: BoundedContextQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<QueryResponse, HTTPValidationError>({
        path: `/bounded-context/query`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),

    /**
     * @description استریم SSE برای جریان سطح bounded context.
     *
     * @tags bounded-context
     * @name BoundedContextStreamQueryFrontBoundedContextStreamqueryPost
     * @summary Bounded Context Stream Query
     * @request POST:/bounded-context/streamquery
     */
    boundedContextStreamQueryFrontBoundedContextStreamqueryPost: (
      data: BoundedContextQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<any, HTTPValidationError>({
        path: `/bounded-context/streamquery`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),
  };
  entity = {
    /**
     * @description چت در سطح موجودیت — ساخت/ویرایش entity.
     *
     * @tags entity
     * @name EntityQueryFrontEntityQueryPost
     * @summary Entity Query
     * @request POST:/entity/query
     */
    entityQueryFrontEntityQueryPost: (
      data: EntityQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<QueryResponse, HTTPValidationError>({
        path: `/entity/query`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),

    /**
     * @description استریم SSE برای جریان سطح entity.
     *
     * @tags entity
     * @name EntityStreamQueryFrontEntityStreamqueryPost
     * @summary Entity Stream Query
     * @request POST:/entity/streamquery
     */
    entityStreamQueryFrontEntityStreamqueryPost: (
      data: EntityQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<any, HTTPValidationError>({
        path: `/entity/streamquery`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),
  };
  apiGroup = {
    /**
     * @description چت در سطح گروه عملیات — ساخت/ویرایش api group و operation.
     *
     * @tags api-group
     * @name ApiGroupQueryFrontApiGroupQueryPost
     * @summary Api Group Query
     * @request POST:/api-group/query
     */
    apiGroupQueryFrontApiGroupQueryPost: (
      data: ApiGroupQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<QueryResponse, HTTPValidationError>({
        path: `/api-group/query`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),

    /**
     * @description استریم SSE برای جریان سطح api group.
     *
     * @tags api-group
     * @name ApiGroupStreamQueryFrontApiGroupStreamqueryPost
     * @summary Api Group Stream Query
     * @request POST:/api-group/streamquery
     */
    apiGroupStreamQueryFrontApiGroupStreamqueryPost: (
      data: ApiGroupQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<any, HTTPValidationError>({
        path: `/api-group/streamquery`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),
  };
  operation = {
    /**
     * @description چت در سطح عملیات — ساخت/ویرایش/حذف application service.
     *
     * @tags operation
     * @name OperationQueryFrontOperationQueryPost
     * @summary Operation Query
     * @request POST:/operation/query
     */
    operationQueryFrontOperationQueryPost: (
      data: OperationQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<QueryResponse, HTTPValidationError>({
        path: `/operation/query`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),

    /**
     * @description استریم SSE برای جریان سطح operation.
     *
     * @tags operation
     * @name OperationStreamQueryFrontOperationStreamqueryPost
     * @summary Operation Stream Query
     * @request POST:/operation/streamquery
     */
    operationStreamQueryFrontOperationStreamqueryPost: (
      data: OperationQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<any, HTTPValidationError>({
        path: `/operation/streamquery`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),
  };
  workflow = {
    /**
     * @description چت در سطح فرایند — ساخت workflow و import BPMN.
     *
     * @tags workflow
     * @name WorkflowQueryFrontWorkflowQueryPost
     * @summary Workflow Query
     * @request POST:/workflow/query
     */
    workflowQueryFrontWorkflowQueryPost: (
      data: WorkflowQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<QueryResponse, HTTPValidationError>({
        path: `/workflow/query`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),

    /**
     * @description استریم SSE برای جریان سطح workflow.
     *
     * @tags workflow
     * @name WorkflowStreamQueryFrontWorkflowStreamqueryPost
     * @summary Workflow Stream Query
     * @request POST:/workflow/streamquery
     */
    workflowStreamQueryFrontWorkflowStreamqueryPost: (
      data: WorkflowQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<any, HTTPValidationError>({
        path: `/workflow/streamquery`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),
  };
  caseType = {
    /**
     * @description چت در سطح پرونده — ساخت case type و import CMMN.
     *
     * @tags case-type
     * @name CaseTypeQueryFrontCaseTypeQueryPost
     * @summary Case Type Query
     * @request POST:/case-type/query
     */
    caseTypeQueryFrontCaseTypeQueryPost: (
      data: CaseTypeQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<QueryResponse, HTTPValidationError>({
        path: `/case-type/query`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),

    /**
     * @description استریم SSE برای جریان سطح case type.
     *
     * @tags case-type
     * @name CaseTypeStreamQueryFrontCaseTypeStreamqueryPost
     * @summary Case Type Stream Query
     * @request POST:/case-type/streamquery
     */
    caseTypeStreamQueryFrontCaseTypeStreamqueryPost: (
      data: CaseTypeQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<any, HTTPValidationError>({
        path: `/case-type/streamquery`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),
  };
  service = {
    /**
     * @description چت در سطح سرویس‌های بکند — ساخت/ویرایش/حذف سرویس یا درون‌ریزی swagger.
     *
     * @tags service
     * @name ApiServiceQueryFrontServiceQueryPost
     * @summary Api Service Query
     * @request POST:/service/query
     */
    apiServiceQueryFrontServiceQueryPost: (
      data: ApiServiceQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<QueryResponse, HTTPValidationError>({
        path: `/service/query`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),

    /**
     * @description استریم SSE برای جریان سرویس‌ها (CRUD + import swagger).
     *
     * @tags service
     * @name ApiServiceStreamQueryFrontServiceStreamqueryPost
     * @summary Api Service Stream Query
     * @request POST:/service/streamquery
     */
    apiServiceStreamQueryFrontServiceStreamqueryPost: (
      data: ApiServiceQueryRequest,
      params: RequestParams = {},
    ) =>
      this.request<any, HTTPValidationError>({
        path: `/service/streamquery`,
        method: "POST",
        body: data,
        type: ContentType.Json,
        format: "json",
        ...params,
      }),
  };
}
