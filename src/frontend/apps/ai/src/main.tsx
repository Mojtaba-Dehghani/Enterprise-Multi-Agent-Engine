import { mount } from "./App/renderApp";

const root = document.getElementById("root") as HTMLDivElement;

mount(root, { basename: "/kcs-manager" });
