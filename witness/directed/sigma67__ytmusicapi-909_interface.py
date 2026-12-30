"""Issue 909 and PlaylistsMixin.get_playlist promise all available tracks
when limit exceeds the playlist or is None. Simulate just the browse transport
using the two continuation shapes in continuations.py. Observe track titles,
independent of the transport used for the second page.
"""
CASES = [("shelf", 5000), ("item", None)]


def probe(case):
    from ytmusicapi.mixins.playlists import PlaylistsMixin

    style, limit = case

    def song(title):
        run = {"text": title, "navigationEndpoint": {"watchEndpoint": {"videoId": title}}}
        column = {"musicResponsiveListItemFlexColumnRenderer": {"text": {"runs": [run]}}}
        return {"musicResponsiveListItemRenderer": {"flexColumns": [column]}}

    shelf = {"contents": [song("First")]}
    if style == "shelf":
        shelf["continuations"] = [{"nextContinuationData": {"continuation": "more"}}]
        page = {"continuationContents": {"musicPlaylistShelfContinuation": {"contents": [song("Last")]}}}
    else:
        endpoint = {"continuationCommand": {"token": "more"}}
        shelf["contents"].append({"continuationItemRenderer": {"continuationEndpoint": endpoint}})
        page = {"onResponseReceivedActions": [
            {"appendContinuationItemsAction": {"continuationItems": [song("Last")]}}
        ]}
    header = {"thumbnail": {"musicThumbnailRenderer": {"thumbnail": {"thumbnails": []}}},
              "title": {"runs": [{"text": "Playlist"}]}, "subtitle": {"runs": []},
              "secondSubtitle": {"runs": [{"text": "2 songs"}]}}
    primary = {"sectionListRenderer": {"contents": [{"musicResponsiveHeaderRenderer": header}]}}
    secondary = {"sectionListRenderer": {"contents": [{"musicPlaylistShelfRenderer": shelf}]}}
    initial = {"contents": {"twoColumnBrowseResultsRenderer": {
        "tabs": [{"tabRenderer": {"content": primary}}], "secondaryContents": secondary}}}

    class Offline:
        def _send_request(self, endpoint, body, additionalParams=""):
            if body.get("continuation") == "more" or "more" in additionalParams:
                return page
            return initial

    playlist = PlaylistsMixin.get_playlist(Offline(), "PLsample", limit=limit)
    return [t["title"] for t in playlist["tracks"]], ["First", "Last"]
