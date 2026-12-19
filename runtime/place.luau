local service = game:GetService("AssetService")
local key = "Robloxset_" .. cfg.slot
local previous = workspace:FindFirstChild(key)
assert(not previous or previous:GetAttribute("RobloxsetSlot") == cfg.slot, "Occupied slot")
assert(
	not previous or previous:GetAttribute("PreviewOnly") or (cfg.id and previous:GetAttribute("AssetId") == cfg.id),
	"Cannot overwrite a permanent asset"
)
local model
if cfg.id then
	model = service:LoadAssetAsync(tonumber(cfg.id))
	for _, obj in model:GetDescendants() do
		assert(not obj:IsA("LuaSourceContainer"), "Unexpected code in model")
		if obj:IsA("BasePart") then
			obj.Anchored = true
		end
	end
else
	local b = game:GetService("EncodingService"):Base64Decode(buffer.fromstring(cfg.mesh))
	local count = buffer.readu32(b, 0)
	local mesh = assert(service:CreateEditableMesh(), "Mesh memory budget")
	local ids, colors = {}, {}
	for i = 0, count - 1 do
		local k = 4 + i * 15
		ids[i] = mesh:AddVertex(Vector3.new(buffer.readf32(b, k), buffer.readf32(b, k + 4), buffer.readf32(b, k + 8)))
		colors[i] = mesh:AddColor(
			Color3.fromRGB(buffer.readu8(b, k + 12), buffer.readu8(b, k + 13), buffer.readu8(b, k + 14)),
			1
		)
	end
	for k = 4 + count * 15, buffer.len(b) - 6, 6 do
		local a, c, d = buffer.readu16(b, k), buffer.readu16(b, k + 2), buffer.readu16(b, k + 4)
		local face = mesh:AddTriangle(ids[a], ids[c], ids[d])
		mesh:SetFaceColors(face, { colors[a], colors[c], colors[d] })
	end
	local part = service:CreateMeshPartAsync(Content.fromObject(mesh))
	part.Name = cfg.name
	part.Anchored = true
	part.Color = Color3.new(1, 1, 1)
	part.CanCollide = false
	model = Instance.new("Model")
	part.Parent = model
end
model.Name = key
model:SetAttribute("RobloxsetSlot", cfg.slot)
model:SetAttribute("LibraryModel", cfg.name)
model:SetAttribute("AssetId", cfg.id)
model:SetAttribute("PreviewOnly", not cfg.id)
local box, size = model:GetBoundingBox()
assert(size.Magnitude > 0, "Empty model")
local target = CFrame.new(cfg.x, cfg.y + size.Y / 2, cfg.z) * CFrame.Angles(0, math.rad(cfg.yaw), 0)
model:PivotTo(target * box:ToObjectSpace(model:GetPivot()))
if previous then
	previous:Destroy()
end
model.Parent = workspace
if not game:GetService("RunService"):IsRunning() then
	game:GetService("ChangeHistoryService"):SetWaypoint("Place " .. key)
end
return { name = key, size = tostring(size), position = tostring(model:GetBoundingBox().Position), preview = not cfg.id }
