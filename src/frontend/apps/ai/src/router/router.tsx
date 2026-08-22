import { useMemo } from "react";
import { createBrowserRouter, RouterProvider } from "react-router-dom";

import { routes } from "./routes";

function RouterConfig({ basename }: { basename?: string }) {
  const router = useMemo(
    () =>
      createBrowserRouter(routes, {
        basename,
      }),
    [basename],
  );
  return <RouterProvider router={router} />;
}

export default RouterConfig;
