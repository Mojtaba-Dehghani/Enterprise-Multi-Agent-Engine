import { createContext, useContext, useEffect, useMemo, useState } from "react";

export const DarkModeContext = createContext<any>(false);

export function DarkModeProvider(props: any) {
  const [darkMode, setDarkMode] = useState(
    localStorage.getItem("THEME") === "dark",
  );

  useEffect(() => {
    localStorage.setItem("THEME", darkMode ? "dark" : "light");
    if (darkMode) {
      document.getElementById("mode")?.classList.add("dark");
    } else {
      document.getElementById("mode")?.classList.remove("dark");
    }
  }, [darkMode]);

  function toggleDarkMode() {
    setDarkMode((prevDarkMode) => !prevDarkMode);
  }

  // Use useMemo to memoize the context value
  const contextValue = useMemo(
    () => ({ darkMode, toggleDarkMode }),
    [darkMode],
  );

  return (
    <DarkModeContext.Provider value={contextValue}>
      {props.children}
    </DarkModeContext.Provider>
  );
}

export function useDarkMode() {
  const context = useContext(DarkModeContext);
  if (!context) {
    throw new Error("useDarkMode must be used within a DarkModeProvider");
  }
  return context;
}
