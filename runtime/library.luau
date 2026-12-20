local encoding = game:GetService("EncodingService")
local function decode(s)
	return encoding:Base64Decode(buffer.fromstring(s))
end
local cfg = game:GetService("HttpService"):JSONDecode(buffer.tostring(decode(payload)))
local key = "Robloxset_" .. cfg.kind .. "_" .. cfg.slot
local manifest = cfg.ids and game:GetService("HttpService"):JSONEncode(cfg.ids)
local function owned(parent, name)
	local obj = parent:FindFirstChild(name)
	assert(not obj or obj:GetAttribute("RobloxsetImport") == key, "Name in use: " .. name)
	if obj and obj:GetAttribute("AssetIds") then
		assert(cfg.ids, "Cannot replace permanent asset with preview")
		local old = game:GetService("HttpService"):JSONDecode(obj:GetAttribute("AssetIds"))
		for k, v in old do
			assert(cfg.ids[k] == v, "Choose a new slot for another permanent asset")
		end
	end
	return obj
end
local function put(obj, parent, name)
	local old = owned(parent, name)
	obj.Name = name
	obj:SetAttribute("RobloxsetImport", key)
	obj:SetAttribute("LibraryAsset", cfg.label)
	obj:SetAttribute("AssetIds", manifest)
	obj:SetAttribute("PreviewOnly", not cfg.ids)
	if old then
		old:Destroy()
	end
	obj.Parent = parent
end
local function uri(id)
	local value = assert(cfg.ids[id])
	assert(value:match("^[1-9]%d*$"))
	return "rbxassetid://" .. value
end
local function content(id)
	if cfg.ids then
		return Content.fromUri(uri(id))
	end
	local size = Vector2.new(cfg.size, cfg.size)
	local img = assert(game:GetService("AssetService"):CreateEditableImage({ Size = size }), "Image budget exhausted")
	img:WritePixelsBuffer(Vector2.zero, size, decode(cfg.maps[id]))
	return Content.fromObject(img)
end
local result = { name = key }
if cfg.kind == "animation" and cfg.ids then
	local clip = Instance.new("Animation")
	clip.AnimationId = uri("Animation")
	put(clip, game:GetService("ReplicatedStorage"), key)
	result.animationId = clip.AnimationId
elseif cfg.kind == "animation" then
	local nodes = {}
	local enums = {
		Priority = Enum.AnimationPriority,
		EasingStyle = Enum.PoseEasingStyle,
		EasingDirection = Enum.PoseEasingDirection,
	}
	for index, item in cfg.nodes do
		local obj = Instance.new(item[1])
		for k, v in item[3] do
			if k == "CFrame" then
				v = CFrame.new(table.unpack(v))
			elseif enums[k] then
				v = assert(enums[k]:FromValue(v))
			end
			obj[k] = v
		end
		if index > 1 then
			obj.Parent = nodes[item[2]]
		end
		nodes[index] = obj
	end
	local sequence = nodes[1]
	result.frames = #sequence:GetKeyframes()
	result.localId = game:GetService("KeyframeSequenceProvider"):RegisterKeyframeSequence(sequence)
	put(sequence, game:GetService("ReplicatedStorage"), key)
	if cfg.play then
		local char = assert(game.Players.LocalPlayer.Character, "Character not ready")
		local animator = assert(char:FindFirstChildWhichIsA("Animator", true), "Animator not ready")
		for _, track in animator:GetPlayingAnimationTracks() do
			if track.Name == key then
				track:Stop()
			end
		end
		local animation = Instance.new("Animation")
		animation.Name = key
		animation.AnimationId = result.localId
		local track = animator:LoadAnimation(animation)
		track.Name = key
		track:Play()
		task.wait(0.12)
		result.playing = track.IsPlaying
		result.duration = track.Length
	end
elseif cfg.kind == "sky" then
	local lighting = game:GetService("Lighting")
	for _, sky in lighting:GetChildren() do
		assert(
			not sky:IsA("Sky") or sky:GetAttribute("RobloxsetImport") == key,
			"Existing Sky: keep it or move it first"
		)
	end
	local sky = Instance.new("Sky")
	for face in cfg.maps do
		sky["Skybox" .. face .. "Content"] = content(face)
	end
	for _, prop in { "StarCount", "CelestialBodiesShown", "SunAngularSize", "MoonAngularSize" } do
		if cfg.sky[prop] ~= nil then
			sky[prop] = cfg.sky[prop]
		end
	end
	if cfg.sky.SkyboxOrientation then
		sky.SkyboxOrientation = Vector3.new(table.unpack(cfg.sky.SkyboxOrientation))
	end
	put(sky, lighting, key)
	result.faces = 6
elseif cfg.kind == "material" then
	local variant = Instance.new("MaterialVariant")
	variant.BaseMaterial = Enum.Material[cfg.base]
	variant.StudsPerTile = cfg.tile
	for map in cfg.maps do
		variant[map .. "MapContent"] = content(map)
	end
	owned(workspace, key)
	put(variant, game:GetService("MaterialService"), key)
	local part = Instance.new("Part")
	part.Size = Vector3.new(6, 1, 6)
	part.Anchored = true
	part.Position = Vector3.new(table.unpack(cfg.at))
	part.Material = variant.BaseMaterial
	part.MaterialVariant = key
	put(part, workspace, key)
	result.maps = 4
else
	local anchor = Instance.new("Part")
	anchor.Size = Vector3.one
	anchor.Anchored = true
	anchor.CanCollide = false
	anchor.Transparency = 1
	anchor.Position = Vector3.new(table.unpack(cfg.at))
	result.emitters = 0
	for id in cfg.maps do
		local emitter = Instance.new("ParticleEmitter")
		emitter.Name = id
		emitter.TextureContent = content(id)
		local spec = cfg.emitters[id]
		emitter.Color = ColorSequence.new(Color3.fromRGB(table.unpack(spec.color)))
		emitter.LightEmission = spec.light
		emitter.Speed = NumberRange.new(spec.speed[1], spec.speed[2])
		emitter.SpreadAngle = Vector2.new(spec.spread, spec.spread)
		emitter.Rate = spec.rate
		emitter.Size = NumberSequence.new(spec.size)
		emitter.Lifetime = NumberRange.new(spec.lifetime)
		emitter.Transparency = NumberSequence.new(0, 1)
		if spec.grid > 1 then
			emitter.FlipbookLayout = if spec.grid == 4
				then Enum.ParticleFlipbookLayout.Grid4x4
				else Enum.ParticleFlipbookLayout.Grid8x8
			emitter.FlipbookMode = Enum.ParticleFlipbookMode.OneShot
		end
		emitter.Parent = anchor
		result.emitters += 1
	end
	put(anchor, workspace, key)
end
if not game:GetService("RunService"):IsRunning() then
	game:GetService("ChangeHistoryService"):SetWaypoint("Import " .. key)
end
return result
