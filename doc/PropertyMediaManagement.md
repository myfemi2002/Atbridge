# Property media management

Property media is stored as authenticated `PropertyMedia` records. Admins can
upload JPEG, PNG, WebP, MP4 and PDF floor-plan content through
`POST /api/v1/admin/properties/{property_id}/media/upload`. The API validates
file signatures, size limits and selected media type before persisting the file
under the configured document storage root.

Media records support category, caption, alternative text, cover selection,
ordering, enabled state, video, rotation frames and panorama types. The admin
API supports list, update and delete operations. Published catalogue detail
pages load only enabled media through the authenticated media endpoint.

The customer gallery provides a responsive main image, thumbnails, navigation,
zoom, full-screen preview, video controls and exterior rotation controls when
at least two ordered `rotation` frames exist. A panorama preview control is
shown only when an administrator has uploaded a `panorama` record. Panorama
assets must be genuine approved equirectangular photographs; the current
preview provides controlled horizontal exploration and does not claim to be a
full immersive WebGL tour. The system does not generate or infer live-property
views.

Demonstration image generation is intentionally not seeded into live property
records. Administrators must upload approved property media before publication.
