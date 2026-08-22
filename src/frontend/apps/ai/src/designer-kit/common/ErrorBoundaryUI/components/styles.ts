interface Styles {
  container?: React.CSSProperties;
  innerContainer?: React.CSSProperties;
  titleContainer?: React.CSSProperties;
  title?: React.CSSProperties;
  errorComponent?: React.CSSProperties;
  bodyContainer?: React.CSSProperties;
  scrollbar?: (skin: string) => React.CSSProperties;
  message?: React.CSSProperties;
  actionBar?: React.CSSProperties;
}
export const styles: Styles = {
  container: {
    display: "flex",
    justifyContent: "center",
    position: "relative",
    top: "2.5rem",
  },
  innerContainer: {
    display: "flex",
    justifyContent: "center",
    flexDirection: "column",
    // width: "450px"
    // maxWidth: "450px"
  },
  titleContainer: {
    display: "flex",
    justifyContent: "center",
    fontSize: "32px",
  },
  title: {
    fontSize: "inherit",
    margin: "0 5px",
    color: "#5e5873",
  },
  errorComponent: {
    display: "flex",
    justifyContent: "center",
    opacity: "0.75",
    margin: "0 auto",
  },
  bodyContainer: {
    display: "flex",
    flexDirection: "column",
    justifyContent: "space-between",
    width: "550px",
    // maxWidth: "550px"
  },
  scrollbar: (skin: string) => ({
    color: skin !== "dark" ? "#1b1b43" : "#fff",
  }),
  message: {
    height: "280px",
    maxHeight: "280px",
    direction: "ltr",
    padding: "2rem 1.5rem",
    backgroundColor: "rgba(27, 27, 67, 0.15)",
    borderRadius: "3px",
    fontFamily: "monospace",
    lineHeight: "1.9rem",
    color: "#5e5873",
  },
  actionBar: {
    display: "flex",
    justifyContent: "start",
    alignItems: "center",
    marginTop: "10px",
  },
};
