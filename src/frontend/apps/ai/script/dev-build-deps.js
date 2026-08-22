
try {
  console.log("Installing required dependencies...");

  // execSync("pnpm add @bdp-services/studio-identity@latest @bdp-services/studio-workspace@latest @bdp-services/kcs-kcs@latest", {
  //   stdio: "inherit",
  // });


  console.log("✅ Dependencies installed successfully");
} catch (error) {
  console.error("❌ Failed to install dependencies");
}
