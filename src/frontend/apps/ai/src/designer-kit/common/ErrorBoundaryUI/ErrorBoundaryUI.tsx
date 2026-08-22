import { styles } from "./components/styles";
import { ScrollArea } from "@core-kit/scroll-area";

import { KdpaSecondaryButton } from "kdpa-components";
import ErrorImg from "./components/ErrorImg";

export interface ErrorBoundaryUIType {
  error: unknown;
}

function ErrorBoundaryUI({ error }: ErrorBoundaryUIType) {
  return (
    <div style={styles.container}>
      <div style={styles.innerContainer}>
        <div style={styles.titleContainer}>
          <h6 style={styles.title}>خطایی رخ داده است</h6>
          {/*<Code />*/}
        </div>

        <ErrorImg />

        <div style={styles.bodyContainer}>
          <ScrollArea style={styles.message}>{`${error}`}</ScrollArea>

          <div style={styles.actionBar}>
            <div>
              {/* <KdpaSecondaryButton
                  className="px-1 ms-50"
                  onClick={() => navigate("/")}
                >
                  بازگشت به خانه
                </KdpaSecondaryButton>
                <KdpaPrimaryButton
                  className="px-1 ms-50"
                  // onClick={handleOpenModal}
                >
                  گزارش خطا
                </KdpaPrimaryButton> */}
              <KdpaSecondaryButton
                className="px-1 ms-50"
                onClick={() => document.location.reload()}
              >
                بارگذاری مجدد
              </KdpaSecondaryButton>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default ErrorBoundaryUI;
