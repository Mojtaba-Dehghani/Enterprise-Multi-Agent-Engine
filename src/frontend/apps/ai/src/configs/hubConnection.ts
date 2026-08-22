import { env } from "env.ts";
import * as signalR from "@microsoft/signalr";

import { KasraCredential } from "./graphQl";

const WS_URL = env.VITE_PUBLIC_API_URL;
const isDEV = import.meta.env.DEV;
const VITE_NOTIFICATION = import.meta.env.VITE_NOTIFICATION;

const { accessToken, tokenType }: KasraCredential = localStorage.getItem(
  "kasra_credential"
)
  ? JSON.parse(localStorage.getItem("kasra_credential") || "") || {}
  : {};

export const hubConnection = new signalR.HubConnectionBuilder()
  .withUrl(WS_URL + VITE_NOTIFICATION, {
    accessTokenFactory: () =>
      isDEV && tokenType && accessToken ? `${tokenType} ${accessToken}` : "",

    withCredentials: true
  })
  .configureLogging(signalR.LogLevel.None)
  .withAutomaticReconnect()
  .build();
