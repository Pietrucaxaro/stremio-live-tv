# Live TV for Stremio

One account add-on with country rows for Malta, Italy, Spain and the United Kingdom. The permanent manifest ID is `org.personal.tvmtiteuk`. Keep the same repository name and URL for future releases.

## Preview on Windows

Double-click `Preview-on-laptop.cmd` with Python 3 installed. Keep its window open while testing. The setup page offers the Stremio install link and a copyable manifest address. Close the window to stop the preview. Use the hosted address for permanent installation across devices.

## Publish once

Use this directory (the one containing build.py) as the root of a repository on branch main. Include the .github/workflows directory. In repository Settings → Pages, select GitHub Actions. The publish workflow deploys docs on pushes to main. Run the workflow manually if Pages was enabled after the first push. The repository must allow the workflow to push updated channel snapshots to main for scheduled refreshes.

Open https://OWNER.github.io/REPOSITORY/ for setup. Install using the same Stremio account on all devices. The optional Streaming Catalogs link configures provider discovery. Cinemeta supplies Popular. Provider coverage for Malta and external app handoffs need checking on your device.

## Channel selection and checks

The main rows use the saved Malta results, with major channels first. Discover also exposes a separate catalogue for each country's other feeds through the Unverified filter. Results describe a network response from a dated test. A check reads the start of HLS, DASH or MPEG-TS data. For playback verification use the TV stick and check picture, sound, channel switching and reopening. The snapshot contains third-party relays as well as broadcaster URLs.

Run `py -3 check_channel.py mt TVM` or `py -3 check_channel.py it "Rai 1"` to check a single channel from the current network. This command leaves the saved results alone.

The hosted workflow refreshes weekly, validates the complete catalogue and publishes it behind the existing URL. A failed build leaves the previous deployed site available. A feed's failure is retained against the channel while it is still in the upstream list. Channels withdrawn upstream can disappear. Large country-wide losses block deployment for investigation. The saved Malta checks take precedence for the home rows. New addresses with no Malta response go into Discover until tested.

To update the Malta baseline, run the following in a **working copy** of this folder on the Malta connection, then review and publish the resulting changes. Routine cloud refreshes do not write Malta results.

```powershell
$env:BUILD_FROM = 'Malta (GO)'
try {
    py -3 build.py docs
    if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
    py -3 verify.py
} finally {
    Remove-Item Env:BUILD_FROM
}
```

Files: build.py retrieves sources. catalogues.py assigns rows. verify.py checks catalogue, metadata and stream routes. checks_malta.json and channels.tsv record the earlier checks. docs/index.html is the setup page. The scheduled build never needs a Stremio login.
