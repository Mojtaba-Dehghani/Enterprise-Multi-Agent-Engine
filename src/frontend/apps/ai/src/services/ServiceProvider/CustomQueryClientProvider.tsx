import { hubConnection } from "@/configs/hubConnection";
import {
  showErrorMessage,
  // showWarningMessage,
} from "@/utility/responseMessage/responseMessage";
import { getUserFacingErrorMessage } from "@bdp/graphql-middleware";
import {
  MutationCache,
  QueryCache,
  QueryClient,
  QueryClientProvider,
} from "@tanstack/react-query";
import { GraphQLError } from "graphql";
import { ReactNode, useEffect } from "react";

const DEFAULT_QUERY_ERROR = "خطا در دریافت پاسخ از سرور";

// Custom error handling logic
const queryCache = new QueryCache({
  onError: (error) => {
    try {
      const str = `${error}`;
      const idx = str.indexOf("{");
      if (idx !== -1) {
        const parseError = JSON.parse(str.slice(idx));
        parseError.response?.errors?.find((item: GraphQLError) => {
          if (
            (item.extensions?.code === "AUTH_NOT_AUTHORIZED" ||
              item.extensions?.code === "AUTH_NOT_AUTHENTICATED") &&
            !import.meta.env.DEV &&
            typeof window !== "undefined"
          ) {
            window.location.href = "/auth/not-auth";
          }
        });
      }
    } catch {
      // ignore non-JSON error shapes
    }

    showErrorMessage(getUserFacingErrorMessage(error, DEFAULT_QUERY_ERROR));
  },
});

const mutationCache = new MutationCache({
  onError: (error) => {
    console.error(error);
    showErrorMessage(getUserFacingErrorMessage(error, DEFAULT_QUERY_ERROR));
  },
});

export const queryClient = new QueryClient({
  queryCache,
  mutationCache,
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: false,
    },
  },
});

interface Props {
  children: ReactNode;
}

function CustomQueryClientProvider({ children }: Props) {
  useEffect(() => {
    // ** Check connection state before starting
    if (hubConnection.state === "Disconnected") {
      hubConnection
        .start()
        .then(() => {
          console.info(
            "=======>> start hubConnection:",
            hubConnection.connectionId,
          );
        })
        .catch((error) => {
          console.error("hub error", error);

          // if (import.meta.env.PROD)
          // showWarningMessage("مشکلی در ارتباط با سوکت وجود دارد!");
        });
    }

    // ** Cleanup: Stop connection on unmount
    return () => {
      if (hubConnection.state === "Connected") {
        hubConnection.stop().catch((error) => {
          console.error("Error stopping hub connection:", error);
        });
      }
    };
  }, []); // Empty dependency array ensures this runs once on mount

  return (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
}

export default CustomQueryClientProvider;
